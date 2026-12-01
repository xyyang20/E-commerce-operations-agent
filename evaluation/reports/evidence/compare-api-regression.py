"""Compare real-model API results with the saved independent CSV references."""

import argparse
import json
from collections import Counter
from decimal import Decimal, InvalidOperation
from math import isclose
from pathlib import Path
from statistics import median


EVIDENCE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def same(actual, expected):
    if isinstance(expected, (float, int, Decimal)) and not isinstance(expected, bool):
        return isinstance(actual, (int, float)) and isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-10)
    if isinstance(expected, str) and isinstance(actual, (int, float)):
        try:
            return same(actual, Decimal(expected))
        except InvalidOperation:
            return False
    return actual == expected


def fields(actual, expected, mapping):
    for left, right in mapping.items():
        assert left in actual and same(actual[left], expected[right]), f"{left}: {actual.get(left)!r} vs {expected[right]!r}"


def keys(names):
    return {name: name for name in names.split()}


def rows(actual, expected, mapping):
    assert len(actual) == len(expected), f"{len(actual)} rows vs {len(expected)}"
    for observed, reference in zip(actual, expected):
        fields(observed, reference, mapping)


def scaled(records, fields_to_scale):
    return [{**row, **{out: float(row[source]) * factor for out, (source, factor) in fields_to_scale.items()}} for row in records]


def check(number, out, ref):
    table = out["table"]
    e = out["evidence"]
    if number >= 54:
        if number == 55:
            assert out["status"] == "insufficient_data" and not table and e["scope_reason"] == "outside_snapshot"
            assert ref["first_purchase"] in out["answer"] and ref["last_purchase"] in out["answer"]
            return
        expected_reasons = {
            54: {"ambiguous_period", "ambiguous_ranking_metric"},
            56: {"view_conversion_unavailable", "refunds_unavailable", "margin_unavailable"},
            57: {"current_inventory_unavailable", "promotion_attribution_unavailable", "replenishment_inputs_unavailable"},
        }[number]
        assert out["status"] == "clarification_required"
        assert expected_reasons <= set(e["clarification_reasons"]) and not table and e["sql"] is None
        return
    assert out["status"] == "ok", e.get("error_code") or out["answer"]
    assert table and e["sql_success"] and e["sql"]

    scalar = {
        1: {"total_orders": "orders", "delivered_orders": "delivered", "canceled_orders": "canceled"},
        2: {"item_revenue": "item_brl"}, 3: {"item_revenue": "item_brl", "payment_total": "paid_brl", "freight_total": "freight_brl"},
        4: {"item_revenue": "item_brl", "order_count": "delivered_orders", "aov": "aov_brl"},
        16: {"item_revenue": "item_brl"}, 22: {"cohort_buyers": "jan_first_buyers", "repeat_buyers": "feb_repeat_buyers"},
        28: {"item_revenue": "item_brl", "order_count": "orders", "units": "units", "aov": "aov_brl"},
        33: keys("seller_id timed_orders late_orders rated_orders low_ratings late_rate low_rating_rate"),
        42: {"payment_total": "paid_brl"}, 44: {"method_orders": "credit_card_orders", "matching_orders": "six_plus_orders", "share": "share"},
        48: {"item_revenue": "item_brl"}, 49: {"item_revenue": "item_brl"},
    }
    if number in scalar:
        if number == 4 and e.get("calculation_inputs"):
            table = [{**row, **inputs} for row, inputs in zip(table, e["calculation_inputs"], strict=True)]
        rows(table, [ref], scalar[number])
        if number in (16, 48, 49):
            assert e["filters"]["state"] == ref["customer_state"]
        if number == 28:
            assert e["filters"]["seller_id"] == ref["seller_id"]
        return

    tabular = {
        5: keys("month") | {"order_count": "delivered_orders"},
        6: keys("month") | {"item_revenue": "item_brl", "order_count": "delivered_orders", "aov": "aov_brl"},
        9: keys("category") | {"item_revenue": "item_brl"},
        10: keys("product_id category units"),
        11: keys("category") | {"prior_units": "june_units", "units": "july_units", "prior_item_revenue": "june_brl", "item_revenue": "july_brl", "prior_unit_price": "june_unit_brl", "unit_price": "july_unit_brl"},
        12: keys("category") | {"prior_units": "june_units", "units": "july_units", "active_sellers": "july_sellers", "unit_change": "delta_units"},
        13: keys("category seller_id share") | {"seller_revenue": "seller_brl", "category_revenue": "category_brl"},
        17: keys("share") | {"state": "customer_state", "order_count": "orders"},
        18: {"city": "customer_city", "order_count": "orders"},
        19: keys("category platform_rank") | {"region_rank": "sp_rank", "region_item_revenue": "sp_item_brl", "platform_item_revenue": "platform_item_brl"},
        20: keys("month unique_buyers first_buyers"),
        23: keys("seller_id seller_state") | {"item_revenue": "item_brl", "order_count": "delivered_orders"},
        24: keys("seller_id") | {f"month_{i}_{suffix}": f"{month}_{col}" for i, month in enumerate(("may", "june", "july"), 1) for suffix, col in (("revenue", "brl"), ("orders", "orders"))},
        25: keys("seller_id rank score rating_component delivery_component rated_orders timed_orders market_rating_points market_delivery_points"),
        29: keys("month orders units") | {"item_revenue": "item_brl"},
        32: keys("orders share seller_orders") | {"state": "customer_state"},
        40: keys("product_id rated_orders low_ratings low_rating_rate"),
        41: keys("order_id days_late review_score"),
        43: keys("payment_type orders") | {"payment_total": "paid_brl"},
        47: keys("month canceled_orders cancel_rate first_observed last_observed") | {"total_orders": "orders"},
        50: keys("month sp rj"), 51: keys("category") | {"item_revenue": "item_brl"},
        52: keys("category product_id units rank"), 53: keys("seller_id units category_units share"),
    }
    if number in tabular:
        expected = ref["rows"]
        if number == 47:
            expected = [{**x, "month": x["month"][:10]} for x in expected]
        rows(table, expected, tabular[number])
        if number == 6:
            assert {(x["x"], x["y"], x["unit"]) for x in out["charts"]} == {
                ("month", "item_revenue", "BRL"), ("month", "order_count", "orders"), ("month", "aov", "BRL/order")}
        if number == 29:
            fields(table[-1], ref, keys("revenue_growth order_growth") | {"revenue_change": "delta_brl", "order_change": "delta_orders"})
        return

    if number == 7:
        expected = {**ref, "earlier": ref["rows"][0]["item_brl"], "later": ref["rows"][1]["item_brl"]}
        rows(table, [expected], {"comparison_revenue": "earlier", "current_revenue": "later",
                                  "revenue_change": "delta_brl", "revenue_growth": "growth_rate"})
    elif number == 8:
        measures = {r["measure"]: r for r in table}
        for name, metric in (("Item revenue", "item_brl"), ("Buyers", "unique_buyers"),
                             ("Orders per buyer", "purchase_frequency"), ("Average order value", "aov_brl")):
            expected = {"previous_value": ref["months"][0][metric], "latest_value": ref["months"][1][metric], "change": ref["delta"][metric]}
            fields(measures[name], expected, keys("previous_value latest_value change"))
        for category in ref["largest_absolute_top5"]:
            fields(measures["Category / " + category["category"]], category,
                   {"previous_value": "june_brl", "latest_value": "july_brl", "change": "delta_brl"})
    elif number == 14:
        expected = scaled(sorted(ref["rows"], key=lambda r: -r["pairs"]), {
            "unit_growth": ("rising_volume_share", 100), "price_change": ("median_price_change", 100)})
        table = [{**r, "price_direction": r["price_direction"].lower()} for r in table]
        rows(table, expected, keys("price_direction") | {"sku_month_pairs": "pairs", "distinct_products": "products",
            "median_unit_change": "median_unit_delta", "pairs_with_unit_growth_pct": "unit_growth", "median_price_change_pct": "price_change"})
    elif number == 15:
        variant = "delivered_before_august" if e["filters"].get("delivered_before") else "final_delivery_state"
        rows(table, ref[variant], keys("product_id category planning_units") | {"first_units": "may_units", "middle_units": "june_units", "latest_units": "july_units"})
    elif number == 21:
        rows(table, scaled(ref["largest_15"], {"repeat_pct": ("repeat_rate", 100)}),
             keys("repeat_buyers repeat_pct") | {"first_category": "category", "buyers": "eligible_buyers"})
    elif number == 26:
        rows(table, ref["months"], keys("month share") | {"top_seller_revenue": "top_10_brl", "market_revenue": "platform_brl"})
        fields(table[-1], ref, {"share_change_pp": "delta_percentage_points"})
    elif number == 27:
        filters = e["filters"]
        attribution = filters["attribution"]
        market = filters.get("platform_attribution") or ("single_seller" if attribution == "single_seller" else "all_delivered")
        rows(table, ref["dual_high_variants"][f"{attribution}__{market}"], keys("seller_id timed_orders rated_orders late_rate low_rating_rate") | {"item_revenue": "item_brl"})
        fields(table[0], ref["platform_benchmarks"][market], {"platform_late_rate": "late_rate", "platform_low_rating_rate": "low_rating_rate"})
    elif number == 30:
        rows(table, ref["positive_rows"], keys("product_id") | {"prior_item_revenue": "june_brl", "item_revenue": "july_brl", "revenue_change": "delta_brl"})
        fields(table[0], ref, {"seller_revenue_change": "delta_brl"})
    elif number == 31:
        rows(table, ref["rows"], keys("product_id") | {"item_revenue": "item_brl"})
        fields(table[0], ref, {"top_revenue": "top_5_brl", "seller_revenue": "seller_brl", "top_share": "share"})
    elif number == 34:
        fields(table[0], ref["seller"], keys("seller_id timed_orders late_orders rated_orders low_ratings late_rate low_rating_rate"))
        fields(table[0], ref["platform"], {f"platform_{k}": k for k in keys("timed_orders rated_orders late_rate low_rating_rate")})
        fields(table[0], ref, {"late_difference_pp": "late_difference_percentage_points", "low_rating_difference_pp": "low_rating_difference_percentage_points"})
    elif number in (35, 36):
        comparisons = out.get("investigations", []) if number == 35 else [{**e["statistics"], "groups": table, "grain": e["grain"]}]
        assert [c["grain"] for c in comparisons] == (["timestamp", "day"] if number == 35 else ["day"])
        for c in comparisons:
            expected = ref[c["grain"]]
            for r in c["groups"]:
                fields(r, expected["groups"][r["group"]], keys("n negative rate"))
            assert c["exclusions"] == ref["exclusions"] and c["test"] == "pearson_chi2"
            assert same(c["risk_difference"], expected["risk_difference"])
            assert all(same(x, y) for x, y in zip(c["ci95"], expected["ci95"], strict=True))
    elif number == 37:
        assert e["filters"]["cross_state_only"] is True
        expected = [{**x, "entity": x["seller_id"]} for x in ref["sellers"]] + [
            {**x, "entity": x["seller_state"] + " → " + x["customer_state"]} for x in ref["routes"]]
        rows(table, scaled(expected, {"late_pct": ("late_rate", 100)}),
             keys("entity late_orders late_pct") | {"orders": "timed_orders"})
    elif number == 38:
        filters = e["filters"]
        duration = filters["duration"]
        method = "cont" if filters["percentile_method"] == "continuous" else "disc"
        rows(table, ref["rows"], keys("state valid_orders") |
             {"median_days": f"{duration}_median", "p90_days": f"{duration}_p90_{method}"})
    elif number == 39:
        expected = [{"product_id": None, **ref["overall"]}, *ref["rows"]]
        expected = scaled(expected, {"low_rating_pct": ("low_rating_rate", 100), "text_coverage_pct": ("text_coverage", 100)})
        rows(table, expected, keys("product_id rated_orders low_ratings written_comments low_rating_pct text_coverage_pct delivery_mentions quality_mentions listing_mentions service_mentions"))
        assert all("recurring_themes" in x for x in table[1:])
    elif number == 45:
        example = ref["example"]
        assert all(r["order_id"] == example["order_id"] for r in table)
        rows([r for r in table if r["record_type"] == "total"], [example],
             {"item_revenue": "item_brl", "freight_total": "freight_brl", "payment_total": "paid_brl"})
        rows([r for r in table if r["record_type"] == "item"], example["items"],
             keys("product_id") | {"sequence": "order_item_id", "item_revenue": "price", "freight_total": "freight_value"})
        rows([r for r in table if r["record_type"] == "payment"], example["payments"],
             keys("payment_type") | {"sequence": "payment_sequential", "installments": "payment_installments", "payment_total": "payment_value"})
    elif number == 46:
        assert len(table) == 1
        if "canceled_orders" in table[0]:
            count = table[0]["canceled_orders"]
        else:
            assert e["filters"]["status"] == "canceled"
            count = table[0]["order_count"]
        assert count == ref["canceled_orders"]
        assert (e["filters"]["start"], e["filters"]["end"]) == ("2018-01-01", "2019-01-01")
    else:
        raise AssertionError("Missing comparison")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("attempts", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    oracle = load(EVIDENCE / "ground-truth.json")
    results, durations = {}, []
    for artifact in sorted(args.attempts.glob("ASK-*.json")):
        attempt = load(artifact)
        case_id = attempt["case_id"]
        out = attempt.get("response", {})
        status = out.get("status", attempt.get("error_type"))
        try:
            assert attempt.get("history_matches") and out["question"] == attempt["question"]
            assert out["mode"] == "model" and out["evidence"]["snapshot"] == oracle["snapshot"]
            check(int(case_id.split("-")[1]), out, oracle["cases"][case_id])
            result, detail = "match", ""
        except (AssertionError, KeyError) as error:
            result, detail = "mismatch", str(error) or "Status, scope or figure differs"
        if "timing_ms" in out:
            durations.append(out["timing_ms"])
        results[case_id] = {"comparison": result, "status": status, "request_id": out.get("request_id"), "detail": detail}
    summary = {"coverage": len(results), "checks": dict(Counter(r["comparison"] for r in results.values())),
               "statuses": dict(Counter(r["status"] for r in results.values())),
               "median_ms": median(durations) if durations else None, "transport": "api_only", "results": results}
    if args.output:
        args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, ensure_ascii=False))
    for case_id, result in results.items():
        if result["comparison"] != "match":
            print(case_id, result["status"], result["detail"])


if __name__ == "__main__":
    main()
