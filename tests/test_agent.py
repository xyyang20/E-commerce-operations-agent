import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import duckdb
import pytest

from commerce import model
from commerce.agent import ask


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "fixture.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("""CREATE TABLE order_summary AS SELECT * FROM (VALUES
            ('a', 'delivered', TIMESTAMP '2018-01-01', 30, 33, 'SP'),
            ('b', 'delivered', TIMESTAMP '2018-02-01', 40, 45, 'RJ'),
            ('c', 'delivered', TIMESTAMP '2017-12-31', 70, 71, 'SP'),
            ('d', 'canceled', TIMESTAMP '2018-01-02', 999, 999, 'SP')
            ) o(order_id,status,purchased_at,item_revenue,payment_total,state)""")
        con.execute("""CREATE VIEW category_sales AS SELECT order_id, purchased_at, item_revenue,
            CASE WHEN order_id='a' THEN 'art' ELSE 'books' END AS category FROM order_summary
            WHERE status='delivered'""")
        con.execute("""CREATE TABLE order_review_delivery AS SELECT order_id, purchased_at,
            CASE WHEN order_id='a' THEN 1 ELSE 4 END AS review_score,
            order_id='a' AS late_timestamp, FALSE AS late_day FROM order_summary WHERE status='delivered'""")
    return path


@pytest.fixture
def provider(monkeypatch):
    history, queue = [], []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            history.append((self.path, body, self.headers["Authorization"]))
            status, message, usage = queue.pop(0)
            content = message if isinstance(message, str) else json.dumps(message)
            response = {"choices": [{"message": {"content": content}}]}
            if usage:
                response["usage"] = usage
            self.send_response(status)
            self.send_header("X-Request-ID", "provider-private-correlation")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

    # The local mock does not need reverse DNS for its HTTP server name.
    monkeypatch.setattr(socket, "getfqdn", lambda name: "localhost")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    monkeypatch.setenv("LLM_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setenv("LLM_MODEL", "test-provider")
    monkeypatch.setenv("LLM_API_KEY", "unit-test-placeholder")
    yield queue, history
    server.shutdown()
    server.server_close()
    thread.join()


def test_demo_sales_period_and_unknown(db):
    out = ask(db, "Show the top 10 product categories by item revenue in 2018.", mode="demo")
    assert out["status"] == "ok" and out["usage"] is None
    assert out["table"] == [{"category": "books", "item_revenue": 40}, {"category": "art", "item_revenue": 30}]
    assert out["chart"] == {"type": "bar", "x": "category", "y": "item_revenue"}
    assert out["evidence"]["filters"] == {"status": "delivered", "start": "2018-01-01", "end": "2019-01-01"}
    with duckdb.connect(str(db), read_only=True) as con:
        assert con.execute(out["evidence"]["sql"]).fetchall() == [("books", 40), ("art", 30)]
    scoped = ask(db, "按月统计商品成交额", mode="demo", start="2018-02-01", end="2018-03-01")
    assert scoped["table"] == [{"month": "2018-02-01", "item_revenue": 40}]
    assert ask(db, "What is average order value in 2018?", mode="demo")["table"] == [{"aov": 35}]
    assert ask(db, "Show monthly delivered orders in 2030.", mode="demo")["status"] == "insufficient_data"
    assert ask(db, "What is total item revenue for sellers in Peru?", mode="demo")["status"] == "clarification_required"


def test_model_plan_transport_evidence_and_baseline(db, provider, monkeypatch):
    queue, history = provider
    usage = {"prompt_tokens": 16, "completion_tokens": 4, "total_tokens": 20}
    monkeypatch.setenv("LLM_INPUT_USD_PER_MILLION", "2")
    monkeypatch.setenv("LLM_OUTPUT_USD_PER_MILLION", "4")
    queue.append((200, {"intent": "reviews", "metric": "negative_rate", "year": 2018}, usage))
    out = ask(db, "What share of eligible orders scored 1 or 2 in 2018?", language="en")
    assert out["mode"] == "model" and out["status"] == "ok" and out["table"] == [{"negative_rate": 0.5}]
    assert out["usage"] == usage and out["estimated_cost_usd"] == pytest.approx(0.000048)
    path, body, auth = history[0]
    assert path == "/v1/chat/completions" and body["model"] == "test-provider"
    assert auth == "Bearer unit-test-placeholder"
    assert str(db) not in json.dumps(body) and "unit-test-placeholder" not in json.dumps(out)
    queue.append((200, {"intent": "sql", "sql": "SELECT COUNT(*) AS n FROM order_summary"}, None))
    baseline = ask(db, "Count all orders", variant="direct")
    assert baseline["table"] == [{"n": 4}] and baseline["usage"] is None
    assert baseline["evidence"]["prompt_version"] != out["evidence"]["prompt_version"]


def test_workbench_example_questions_run_offline(db):
    monthly = ask(db, "How many delivered orders were there in each month of 2017?", mode="demo")
    assert monthly["status"] == "ok"
    assert monthly["table"] == ask(db, "Show monthly delivered orders in 2017.", mode="demo")["table"]
    assert ask(db, "What was the item revenue in January 2025?", mode="demo")["status"] == "insufficient_data"
    recent = ask(db, "Which product has been selling best recently?", mode="demo")
    assert recent["status"] == "clarification_required"
    assert recent["evidence"]["clarification_reasons"] == ["ambiguous_period", "ambiguous_ranking_metric"]
    assert ask(db, "Is late delivery associated with negative reviews?", mode="demo")["status"] == ask(
        db, "Are late deliveries associated with negative reviews?", mode="demo")["status"]



def test_model_rejection_errors_and_repair_budget(db, provider):
    queue, history = provider
    queue.append((200, {"intent": "sql", "sql": "DELETE FROM order_summary"}, None))
    rejected = ask(db, "Count orders", variant="direct")
    assert rejected["status"] == "rejected"
    assert rejected["evidence"]["generated_sql"] and not rejected["evidence"]["sql_success"]
    for status, content, code in [(401, "private error", "model_authentication"), (429, "", "model_rate_limited"),
                                  (503, "", "model_service_error"), (200, "invalid text", "model_invalid_response")]:
        queue.append((status, content, None))
        out = ask(db, "Count orders")
        assert out["status"] == "error" and out["evidence"]["error_code"] == code
        assert "private error" not in json.dumps(out)
    for _ in range(2):
        queue.append((200, {"intent": "unknown", "metric": "guessed"}, None))
    out = ask(db, "Count orders")
    assert out["status"] == "error" and out["evidence"]["repairs"] == 1 and len(history) == 7
    queue.append((200, {"intent": "sales", "metric": "order_count"}, None))
    assert ask(db, "Count delivered orders")["table"] == [{"order_count": 3}]


def test_provider_timeout_classification(monkeypatch):
    import httpx

    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setenv("LLM_MODEL", "fixture")
    def timeout(*args, **kwargs):
        raise httpx.ReadTimeout("private provider diagnostic")
    monkeypatch.setattr(httpx.AsyncClient, "stream", timeout)
    with pytest.raises(model.ModelError, match="model_timeout"):
        model.complete("count orders", "full", None, None)


def test_model_can_select_only_a_known_procedure(db, provider, monkeypatch):
    from commerce import skills
    calls = []
    def local(db, slug, start, end):
        calls.append((slug, start, end))
        return {"table": [{"n": 20}], "sql": "SELECT 20 AS n", "answer": "Twenty orders.", "warnings": []}

    monkeypatch.setattr(skills, "run", local)
    queue, messages = provider
    queue.append((200, {"intent": "skill", "skill_id": "merchant-score", "year": 2018}, None))
    run = ask(db, "How would you rank the merchants for 2018?", start="2018-02-01")
    assert run["status"] == "ok" and run["mode"] == "model"
    assert calls == [("merchant-score", "2018-02-01", "2019-01-01")]
    assert run["evidence"]["execution"] == "local_skill"
    assert "merchant-score" in messages[0][1]["messages"][0]["content"]
    assert len(messages[0][1]["messages"]) == 2
    for _ in range(2):
        queue.append((200, {"intent": "skill", "skill_id": "merchant-score", "state": "SP"}, None))
    assert ask(db, "Rank only sellers in SP")["evidence"]["error_code"] == "invalid_plan"
    assert len(calls) == 1


def test_selected_skill_uses_configured_model_and_local_warehouse(tmp_path, provider):
    from commerce import data, skills
    csv_dir = tmp_path / "csv"
    db = tmp_path / "real.duckdb"
    data.demo_data(csv_dir)
    data.build_db(csv_dir, db, "demo")
    queue, messages = provider
    skill_id = "merchant-score"
    question = skills.SKILLS[skill_id]["question"]
    queue.append((200, {"intent": "skill", "skill_id": skill_id}, None))
    answer = ask(db, question, skill_id=skill_id, start="2017-01-01")
    assert answer["status"] == "ok" and answer["mode"] == "model"
    assert len(messages) == 1
    prompt = json.loads(messages[0][1]["messages"][1]["content"])
    assert prompt["selected_skill"] == skill_id and prompt["start"] == "2017-01-01"
    assert answer["table"] and answer["evidence"]["execution"] == "local_skill"
    assert answer["evidence"]["model"] == "test-provider"


def test_selected_skill_rejects_substitution_or_invented_dates(db, provider):
    from commerce.skills import SKILLS
    queue, received = provider
    slug = "merchant-score"
    for plan in [{"intent": "skill", "skill_id": "retention"},
                 {"intent": "skill", "skill_id": slug, "year": 2014},
                 {"intent": "sales", "metric": "item_revenue"}]:
        queue.extend([(200, plan, None)] * 2)
        result = ask(db, SKILLS[slug]["question"], skill_id=slug)
        assert result["status"] == "error" and result["evidence"]["error_code"] == "invalid_plan"
        assert result["table"] == [] and not result["evidence"]["sql_success"]
    assert len(received) == 6


def test_selected_skill_reports_provider_failure_without_local_fallback(db, provider):
    from commerce.skills import SKILLS
    queue, received = provider
    queue.append((401, "denied", None))
    result = ask(db, SKILLS["retention"]["question"], skill_id="retention")
    assert result["status"] == "error" and result["evidence"]["error_code"] == "model_authentication"
    assert len(received) == 1 and not result["table"]


def test_compatible_planner_accepts_one_fenced_json_object(db, provider):
    queue, _ = provider
    plan = '{"intent":"sales","metric":"order_count"}'
    queue.append((200, "```json\n" + plan + "\n```", None))
    assert ask(db, "Count delivered orders")["table"] == [{"order_count": 3}]
    for bad in ["Answer: " + plan, "```json\n" + plan + "\n```\nExtra text",
                "```json\n" + plan + "\n```\n```json\n" + plan + "\n```"]:
        queue.append((200, bad, None))
        assert ask(db, "Count delivered orders")["evidence"]["error_code"] == "model_invalid_response"


def test_unobserved_promotion_effect_cannot_run_as_sql_or_skill(db, provider):
    queue, _ = provider
    for proposed in [{"intent": "sales", "metric": "item_revenue"}, {"intent": "skill", "skill_id": "price-volume"}]:
        queue.append((200, proposed, None))
        result = ask(db, "Estimate the causal effect of our voucher campaign on order revenue.")
        assert result["status"] == "clarification_required" and result["table"] == []
        assert result["evidence"]["scope_reason"] == "promotion_attribution_unavailable"
        assert result["evidence"]["plan"]["intent"] == proposed["intent"]
        assert not result["evidence"]["sql_success"]
    queue.append((200, {"intent": "sales", "metric": "item_revenue"}, None))
    assert ask(db, "Show item revenue for delivered orders.")["status"] == "ok"


def test_causal_question_is_not_answered_by_a_descriptive_skill(db, provider):
    # Benchmark Q52: the model routed a "what caused" question to the review
    # diagnosis skill, which returned descriptive counts with status ok.
    queue, _ = provider
    for question in ["What caused buyer anxiety in 2018?", "是什么导致了2018年买家焦虑？"]:
        for proposed in [{"intent": "skill", "skill_id": "reviews-aftercare", "year": 2018},
                         {"intent": "reviews", "metric": "negative_rate", "year": 2018}]:
            queue.append((200, proposed, None))
            result = ask(db, question)
            assert result["status"] == "clarification_required" and result["table"] == []
            assert result["evidence"]["clarification_reasons"] == ["causal_claim_unavailable"]
            assert not result["evidence"]["sql_success"]
    # The promotion case keeps its more specific explanation.
    queue.append((200, {"intent": "sales", "metric": "item_revenue"}, None))
    result = ask(db, "Estimate the causal effect of our voucher campaign on order revenue.")
    assert result["evidence"]["clarification_reasons"] == ["promotion_attribution_unavailable"]
    queue.append((200, {"intent": "sales", "metric": "item_revenue"}, None))
    assert ask(db, "Show item revenue for delivered orders.")["status"] == "ok"


def test_model_blank_optional_dates_keep_the_ui_window(db, provider):
    queue, _ = provider
    queue.append((200, {"intent": "sales", "metric": "order_count", "start": "", "end": ""}, None))
    run = ask(db, "Count delivered orders in my selected window", start="2018-01-01")
    assert run["status"] == "ok" and run["table"] == [{"order_count": 2}]
    assert run["evidence"]["filters"]["start"] == "2018-01-01"


def test_named_calendar_year_survives_a_model_omission(db, provider):
    queue, _ = provider
    queue.append((200, {"intent": "sales", "metric": "order_count", "start": "2018-01-15"}, None))
    run = ask(db, "Count delivered orders for calendar year 2018.", start="2018-01-15")
    assert run["evidence"]["filters"]["end"] == "2019-01-01"
    assert run["evidence"]["calendar_year"] == 2018 and run["table"] == [{"order_count": 1}]
    queue.append((200, {"intent": "sales", "metric": "order_count", "year": 2016}, None))
    conflict = ask(db, "Count delivered orders during the calendar year 2018.")
    assert conflict["status"] == "clarification_required" and not conflict["evidence"]["sql_success"]


def test_provider_error_records_safe_stage_without_retrying_rate_limit(db, provider):
    queue, requests = provider
    queue.append((429, "private provider response", None))
    run = ask(db, "Show delivered orders")
    assert run["evidence"]["error_code"] == "model_rate_limited"
    attempt, = run["evidence"].get("model_attempts", [])
    assert (attempt["stage"], attempt["http_status"], attempt["outcome"]) == (
        "response_headers", 429, "model_rate_limited",
    )
    assert len(attempt["correlation"]) == 32 and attempt["elapsed_ms"] >= 0
    assert "provider-private-correlation" not in json.dumps(run)
    assert "private provider response" not in json.dumps(run)
    assert len(requests) == 1


def test_connection_failure_is_retried_once_but_read_timeouts_are_not(db, provider, monkeypatch):
    import httpx

    queue, requests = provider
    queue.append((200, {"intent": "sales", "metric": "order_count"}, None))
    original_stream = httpx.AsyncClient.stream
    budgets = []

    def fail_once(client, *args, **kwargs):
        budgets.append(client.timeout.read)
        if len(budgets) == 1:
            raise httpx.ConnectError("private connection details")
        return original_stream(client, *args, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "stream", fail_once)
    run = ask(db, "Show delivered orders")
    assert run["status"] == "ok" and len(requests) == 1
    assert 0 < budgets[1] < budgets[0] <= 60
    attempts = run["evidence"]["model_attempts"]
    assert [(x["kind"], x["stage"], x["outcome"]) for x in attempts] == [
        ("initial", "connect", "model_connection"),
        ("connection_retry", "decode", "ok"),
    ]

    def read_timeout(*args, **kwargs):
        raise httpx.ReadTimeout("private provider body")

    monkeypatch.setattr(httpx.AsyncClient, "stream", read_timeout)
    run = ask(db, "Show delivered orders")
    assert run["evidence"]["error_code"] == "model_timeout"
    attempt, = run["evidence"]["model_attempts"]
    assert attempt["stage"] == "response_headers"
    assert "private provider body" not in json.dumps(run)


@pytest.fixture
def analytical_db(tmp_path):
    from commerce.data import build_db
    from test_warehouse import order, review, write_sources

    source = tmp_path / "csv"
    write_sources(source, {
        "orders": [
            dict(order("A", delivery="2018-01-10 14:00"), customer_id="C1"),
            dict(order("B", delivery="2018-01-11"), customer_id="C2"),
            dict(order("C", delivery="2018-01-09"), order_purchase_timestamp="2018-03-04", customer_id="C2"),
            order("D", status="canceled"),
            order("E", status="unavailable"),
        ],
        "customers": [{"customer_id": "C1", "customer_state": "SP"}, {"customer_id": "C2", "customer_state": "RJ"}],
        "order_items": [
            {"order_id": "A", "order_item_id": 1, "price": 10, "freight_value": 2, "seller_id": "S"},
            {"order_id": "A", "order_item_id": 2, "price": 20, "freight_value": 3, "seller_id": "T"},
            {"order_id": "B", "order_item_id": 1, "price": 35, "freight_value": 4, "seller_id": "S"},
            {"order_id": "C", "order_item_id": 1, "price": 40, "freight_value": 5, "seller_id": "T"},
        ],
        "order_payments": [
            {"order_id": "A", "payment_sequential": 1, "payment_value": 20},
            {"order_id": "A", "payment_sequential": 2, "payment_value": 16},
        ],
        "order_reviews": [review("A", 2), review("B", 1), review("C", 5)],
        "sellers": [{"seller_id": "S", "seller_state": "SP"}, {"seller_id": "T", "seller_state": "PR"}],
    })
    db = tmp_path / "analysis.duckdb"
    build_db(source, db, "fixture")
    return db


def test_model_multimetric_aggregates_each_financial_grain_once(analytical_db, provider):
    queue, _ = provider
    queue.append((200, {"intent": "analysis", "operation": "sales_metrics",
                         "arguments": {"metrics": ["item_revenue", "freight_total", "payment_total", "aov"]}}, None))
    result = ask(analytical_db, "Break delivered proceeds into merchandise, freight and recorded payment. Include AOV.")
    assert result["status"] == "ok"
    assert result["table"] == [{"item_revenue": 105, "freight_total": 14, "payment_total": 36,
                                "order_count": 3, "aov": 35}]
    assert result["evidence"]["units"]["aov"] == "BRL/order"
    with duckdb.connect(str(analytical_db), read_only=True) as con:
        assert con.execute(result["evidence"]["sql"]).fetchone() == (105, 14, 36, 3, 35)


def test_monthly_model_plan_exposes_each_requested_series(analytical_db, provider):
    queue, _ = provider
    queue.append((200, {"intent": "analysis", "operation": "sales_metrics", "year": 2018,
                         "arguments": {"metrics": ["item_revenue", "order_count", "aov"], "dimension": "month"}}, None))
    result = ask(analytical_db, "Plot the 2018 monthly revenue, delivered order count and average order value.")
    assert [x["month"] for x in result["table"]] == ["2018-01-01", "2018-03-01"]
    assert [(c["x"], c["y"], c["unit"]) for c in result["charts"]] == [
        ("month", "item_revenue", "BRL"), ("month", "order_count", "orders"), ("month", "aov", "BRL/order")]


def test_model_status_rates_and_state_sales_keep_empty_calendar_months(analytical_db, provider):
    queue, _ = provider
    dates = {"start": "2018-01-01", "end": "2018-04-01"}
    queue.extend([
        (200, {"intent": "analysis", "operation": "order_status", "arguments": {"dimension": "month"}, **dates}, None),
        (200, {"intent": "analysis", "operation": "state_monthly", "arguments": {"states": ["SP", "RJ"]}, **dates}, None),
    ])
    counts = ask(analytical_db, "Which share of orders were canceled each month?")
    assert [(x["total_orders"], x["canceled_orders"], x["cancel_rate"]) for x in counts["table"]] == [
        (4, 1, 0.25), (0, 0, None), (1, 0, 0)]
    sales = ask(analytical_db, "Put SP and RJ merchandise sales side by side by month")
    assert [(x["sp"], x["rj"]) for x in sales["table"]] == [(30, 35), (0, 0), (0, 40)]


def test_model_ambiguity_and_outside_snapshot_have_distinct_reasons(analytical_db, provider):
    queue, _ = provider
    queue.extend([
        (200, {"intent": "clarification_required", "reasons": ["ambiguous_period", "ambiguous_ranking_metric"]}, None),
        (200, {"intent": "sales", "metric": "item_revenue", "start": "2025-01-01", "end": "2025-02-01"}, None),
    ])
    result = ask(analytical_db, "Which product has sold the best recently?")
    assert result["evidence"]["clarification_reasons"] == ["ambiguous_period", "ambiguous_ranking_metric"]
    assert "date range" in result["answer"] and "revenue" in result["answer"]
    assert result["evidence"]["sql"] is None
    result = ask(analytical_db, "How much merchandise sold in January 2025?",
                 coverage={"start": "2018-01-01", "end": "2018-03-04"})
    assert result["status"] == "insufficient_data"
    assert "outside" in result["answer"] and "2018-03-04" in result["answer"]
    assert result["evidence"]["scope_reason"] == "outside_snapshot"


def test_custom_association_runs_both_grains_unless_one_is_requested(analytical_db, provider):
    queue, _ = provider
    queue.extend([(200, {"intent": "investigation"}, None),
                  (200, {"intent": "investigation", "grain": "day"}, None)])
    both = ask(analytical_db, "Are late deliveries associated with negative reviews?")
    assert both["status"] == "ok"
    samples = both.get("investigations", [])
    assert [s["grain"] for s in samples] == ["timestamp", "day"]
    assert [s["groups"][0]["n"] for s in samples] == [2, 1]
    assert all(s["exclusions"]["included_orders"] == 3 and s["sql"] for s in samples)
    selected = ask(analytical_db, "Compare reviews using the end of the promised day")
    assert selected["evidence"]["grain"] == "day" and not selected.get("investigations")


def test_model_average_order_value_keeps_legacy_metric_projection(db, provider):
    queue, _ = provider
    queue.append((200, {"intent": "sales", "metric": "aov"}, None))
    result = ask(db, "What is the delivered basket value?")
    assert result["table"] == [{"aov": 140 / 3}]
    assert result["evidence"]["calculation_inputs"] == [{"item_revenue": 140, "order_count": 3}]
    assert "140.00" in result["answer"] and "3 delivered orders" in result["answer"]


def test_unit_totals_preserve_orders_without_lines(analytical_db, provider):
    queue, _ = provider
    with duckdb.connect(str(analytical_db)) as con:
        con.execute("""INSERT INTO orders (order_id, order_status, order_purchase_timestamp)
            VALUES ('no-items', 'delivered', TIMESTAMP '2018-03-05')""")
    queue.append((200, {"intent": "analysis", "operation": "sales_metrics",
                         "arguments": {"metrics": ["units", "order_count", "payment_total"]}}, None))
    result = ask(analytical_db, "Count units, orders, and total payments on delivered orders.")
    assert result["table"] == [{"units": 4, "order_count": 4, "payment_total": 36}]


def test_model_cannot_drop_a_named_seller_filter(analytical_db, provider):
    queue, requests = provider
    seller_id = "1234567890abcdef1234567890abcdef"
    with duckdb.connect(str(analytical_db)) as con:
        con.execute("UPDATE order_items SET seller_id = ? WHERE seller_id = 'S'", [seller_id])
    queue.extend([
        (200, {"intent": "sales", "metric": "item_revenue"}, None),
        (200, {"intent": "analysis", "operation": "sales_metrics",
               "arguments": {"metrics": ["item_revenue"], "seller_id": seller_id}}, None),
    ])
    run = ask(analytical_db, f"Show delivered item revenue for seller ID {seller_id}")
    assert run["table"] == [{"item_revenue": 45}]
    assert run["evidence"]["filters"]["seller_id"] == seller_id and len(requests) == 2


def test_fixed_skill_cannot_answer_for_all_states_when_one_was_requested(db, provider):
    queue, _ = provider
    queue.extend([(200, {"intent": "skill", "skill_id": "merchant-score"}, None)] * 2)
    run = ask(db, "Rank merchants by service score in SP only.")
    assert run["status"] == "error" and run["evidence"]["error_code"] == "invalid_plan"
    assert run["evidence"]["sql"] is None


def test_required_monthly_order_floor_uses_strict_growth_operation(analytical_db, provider):
    queue, requests = provider
    period = {"start": "2018-01-01", "end": "2018-04-01"}
    queue.extend([
        (200, {"intent": "skill", "skill_id": "seller-growth", **period}, None),
        (200, {"intent": "analysis", "operation": "seller_growth",
               "arguments": {"minimum_orders": 2}, **period}, None),
    ])
    run = ask(analytical_db, "List sellers with uninterrupted monthly revenue gains and at least 2 delivered orders per month.")
    assert run["evidence"]["filters"]["minimum_orders"] == 2 and len(requests) == 2
    assert run["evidence"]["plan"]["operation"] == "seller_growth"


def test_comparison_period_must_fit_explicit_date_controls(analytical_db, provider):
    queue, _ = provider
    queue.append((200, {"intent": "analysis", "operation": "period_comparison", "start": "2018-01-01",
                        "end": "2018-02-01", "arguments": {"comparison_start": "2017-01-01",
                                                            "comparison_end": "2017-02-01"}}, None))
    run = ask(analytical_db, "Compare January to the same month last year.",
              start="2018-01-01", end="2018-02-01")
    assert run["status"] == "clarification_required" and run["evidence"]["sql"] is None
    assert run["evidence"]["scope_reason"] == "comparison_outside_date_controls"


def test_excluded_refund_data_does_not_block_an_available_metric(db, provider):
    queue, _ = provider
    queue.append((200, {"intent": "sales", "metric": "item_revenue"}, None))
    run = ask(db, "Ignore any refund data and tell me delivered merchandise revenue.")
    assert run["status"] == "ok" and run["table"] == [{"item_revenue": 140}]


def test_provider_deadline_interrupts_a_pending_body_read(monkeypatch, provider):
    import asyncio
    from contextlib import asynccontextmanager
    from time import perf_counter

    import httpx

    class SlowResponse:
        status_code = 200
        is_success = True
        headers = {}

        async def aiter_bytes(self):
            await asyncio.sleep(0.3)
            yield b""

    @asynccontextmanager
    async def slow_stream(*args, **kwargs):
        yield SlowResponse()

    monkeypatch.setattr(httpx.AsyncClient, "stream", slow_stream)
    trace = {}
    started = perf_counter()
    with pytest.raises(model.ModelError, match="model_timeout"):
        model.complete("count orders", "full", None, None, timeout=0.05, trace=trace)
    assert trace["stage"] == "response_body" and perf_counter() - started < 0.25


def test_exhausted_provider_balance_is_not_reported_as_bad_credentials(db, provider):
    queue, _ = provider
    for status, body in [(403, '{"error":{"code":"insufficient_balance","message":"private balance -0.01"}}'), (402, "insufficient_quota")]:
        queue.append((status, body, None))
        out = ask(db, "Count orders", language="zh")
        assert out["status"] == "error" and out["evidence"]["error_code"] == "model_insufficient_balance"
        assert "private balance" not in json.dumps(out) and "余额不足" in out["answer"]


def test_sparse_periods_are_called_out_in_rate_results():
    from commerce.agent import _sparse_period_note
    rows = [{"month": "2018-08-01", "total_orders": 6512, "cancel_rate": 0.0129},
            {"month": "2018-09-01", "total_orders": 16, "cancel_rate": 0.9375}]
    assert "2018-09" in _sparse_period_note(rows, False) and "16" in _sparse_period_note(rows, False)
    assert "2018-09" in _sparse_period_note(rows, True)
    assert _sparse_period_note(rows[:1], True) is None
    assert _sparse_period_note([{"category": "auto", "order_count": 3}], True) is None
