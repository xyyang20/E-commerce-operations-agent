"""Verify browser captures against the authored inputs and read-only run history."""

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
CASES = REPO / "tests/ask_agent_natural_language_query_test_cases.md"
INPUTS = dict(re.findall(
    r"^### (ASK-\d{2})[^\n]*\n\s*\*\*Test Input\*\*\n\s*> ([^\n]*)",
    CASES.read_text(encoding="utf-8"), re.MULTILINE,
))


def format_number(value, digits):
    rounded = Decimal(str(value)).quantize(Decimal(10) ** -digits, rounding=ROUND_HALF_UP)
    return f"{rounded:,.{digits}f}"


def display_metric(value, unit):
    if unit in {"fraction", "percent", "%"}:
        return format_number(value * 100 if unit == "fraction" else value, 2) + "%"
    digits = 2 if unit.startswith("BRL") or unit == "percentage points" or not float(value).is_integer() else 0
    if re.fullmatch(r"orders?\s*/\s*buyer", unit, re.I):
        digits = 4
    return format_number(value, digits)


def compare_series(capture, charts, drawn, table):
    details = []
    for index, (chart, visible) in enumerate(zip(charts, drawn)):
        unit = chart["unit"]
        x, y = chart["x"], chart["y"]
        if chart["type"] == "line":
            expected = []
            for row in table:
                value = row.get(y)
                label = "No data" if value is None else display_metric(value, unit)
                suffix = f" {unit}" if value is not None and unit and unit not in {"fraction", "percent", "%"} else ""
                expected.append(f"{row[x]} · {label}{suffix}")
            actual = capture.get("chart_tooltips", {}).get(str(index), [])
        else:
            expected = [{"label": str(row[x]).replace("_", " ").casefold(), "value": display_metric(row[y], unit)}
                        for row in table if type(row.get(y)) in (int, float)]
            actual = [{**bar, "label": (bar["label"] or "").casefold()} for bar in visible["bars"]]
        details.append({"column": y, "expected_points": len(expected), "actual_points": len(actual),
                        "comparison": expected == actual})
    return {"api_chart": charts, "ui_series": len(drawn),
            "comparison": len(charts) == len(drawn) and all(item["comparison"] for item in details), "series": details}


def compare_chart(capture, response):
    chart = response.get("chart")
    drawn = capture.get("ui", {}).get("chart", [])
    if response.get("charts"):
        return compare_series(capture, response["charts"], drawn, response.get("table", []))
    if not chart or not drawn:
        return {"api_chart": chart, "ui_series": len(drawn), "comparison": None}
    numeric = [
        row for row in response.get("table", [])
        if type(row.get(chart["y"])) in (float, int)
    ]
    if chart["type"] == "line":
        unit = drawn[0].get("unit")
        want = [
            f"{row.get(chart['x'])} · {format_number(row[chart['y']], 2 if unit == 'BRL' else 0)}"
            + (f" {unit}" if unit else "") for row in numeric
        ]
        actual = capture.get("chart_tooltips", {}).get("0", capture.get("trend_tooltips", []))
    else:
        want = [
            {"label": str(row.get(chart["x"])).replace("_", " ").casefold(),
             "value": format_number(row[chart["y"]], 0 if float(row[chart["y"]]).is_integer() else 2)}
            for row in numeric
        ]
        actual = [{**row, "label": (row["label"] or "").casefold()} for row in drawn[0]["bars"]]
    return {
        "api_chart": chart, "ui_series": len(drawn), "ui_unit": drawn[0].get("unit"),
        "expected_points": len(want), "ui_points": len(actual), "comparison": actual == want,
        "actual_if_different": actual if actual != want else None,
        "expected_if_different": want if actual != want else None,
    }


def verify(file, base, root):
    capture = json.loads(file.read_text(encoding="utf-8"))
    case_id = capture["id"]
    raw = file.with_suffix(".response.json")
    result = {"capture": str(file.relative_to(root)), "case_id": case_id}
    result["outbound_exact_original_question"] = (
        capture.get("browser_request") == {"question": INPUTS[case_id], "language": "en"}
        and capture.get("original_input") == INPUTS[case_id]
        and capture.get("textarea_exact") is True
    )
    result["harness_error"] = capture.get("harness_error")
    result["http"] = capture.get("http_status")
    if not raw.is_file():
        return result
    response = json.loads(raw.read_bytes())
    evidence = response.get("evidence", {})
    result["response"] = str(raw.relative_to(root))
    result["request_id"] = response.get("request_id")
    result["status"] = response.get("status")
    result["mode"] = response.get("mode")
    result["snapshot"] = evidence.get("snapshot")
    result["error_code"] = evidence.get("error_code")
    result["skill"] = evidence.get("skill_id")
    result["intent"] = (evidence.get("plan") or {}).get("intent")
    result["elapsed_ms"] = response.get("timing_ms")
    result["row_count"] = len(response.get("table", []))
    result["result_panel_answer_matches"] = capture.get("ui", {}).get("answer") == [response.get("answer")]
    result["executed_sql_available"] = bool(evidence.get("sql")) and evidence.get("sql_success") is True
    result["sql_display_matches_payload"] = (capture.get("ui_evidence") or {}).get("sql") == evidence.get("sql")
    result["chart"] = compare_chart(capture, response)
    table = capture.get("ui_table", capture.get("ui", {})).get("tables", [])
    result["rendered_table_rows"] = [len(t["rows"]) for t in table]
    if result["request_id"]:
        lookup = f"{base}/api/runs/{result['request_id']}"
        with urlopen(lookup, timeout=10) as history:
            recovered = history.read()
            result["history_http"] = history.status
        verified = file.parent / "verified-history" / file.name
        verified.parent.mkdir(exist_ok=True)
        verified.write_bytes(recovered)
        result["verified_history"] = str(verified.relative_to(root))
        result["history_exact_json"] = json.loads(recovered) == response
        result["response_sha256"] = hashlib.sha256(raw.read_bytes()).hexdigest()
    return result


def main():
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:18732"
    root = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT
    all_attempts = []
    for path in sorted(root.glob("*/ASK-??.json")):
        if path.parent.name.startswith(("main-", "retry-")):
            all_attempts.append(verify(path, base, root))
    originals = [entry for entry in all_attempts if entry["capture"].startswith("main-")]
    index = {
        "first_attempt_cases": len(originals),
        "first_attempt_case_ids_missing": sorted(set(INPUTS) - {entry["case_id"] for entry in originals}),
        "first_attempt_runtime_statuses": Counter(entry.get("status") or "no_response" for entry in originals),
        "cases": all_attempts,
    }
    target = root / "verified-index.json"
    target.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in index.items() if key != "cases"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
