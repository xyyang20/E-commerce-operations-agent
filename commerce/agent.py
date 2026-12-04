"""Single-request orchestration for the demo grammar, model planner and direct baseline."""
import re
from pathlib import Path
from time import perf_counter, sleep

import duckdb

from . import clarifications, model, skills
from .plans import Plan, bounds, compile_plan, demo_plan, iso_day
from .query_guard import InvalidSQL, QueryError, Rejected, execute, execute_compiled, validate_sql
from .schema import METRICS
from .settings import model_status


_MESSAGES = {
    "clarification_required": ("请指定支持的指标、分组和日期范围。离线演示可使用页面上的示例问题。", "Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions."),
    "rejected": ("此工作台仅支持对经营数据进行受限的只读分析。", "This workbench supports bounded, read-only analysis of the reporting views."),
    "insufficient_data": ("所选范围内没有足够的符合条件的数据。", "There is insufficient eligible data in the selected range."),
    "model_configuration": ("请在服务端配置模型名称与兼容接口地址。", "Configure the model name and compatible API URL on the server."),
    "model_authentication": ("模型服务拒绝认证。请检查服务端凭据。", "The model service denied authentication. Check the server-side credentials."),
    "model_insufficient_balance": ("模型账户余额不足。请充值或在 .env 中更换 API 密钥后重启服务。", "The model account has insufficient balance. Top it up or set another API key in .env, then restart the service."),
    "model_rate_limited": ("模型服务触发限流，请稍后重试。", "The model service rate limit was reached. Try again later."),
    "model_timeout": ("模型请求超时，请稍后重试。", "The model request timed out. Try again later."),
    "model_connection": ("模型服务连接失败，请检查服务地址与网络。", "The model service could not be reached. Check its URL and network connection."),
    "model_service_error": ("模型服务未能完成请求。", "The model service could not complete this request."),
    "model_invalid_response": ("模型返回的内容不符合结构化响应要求。", "The model returned an invalid structured response."),
    "invalid_plan": ("模型计划未通过字段校验。", "The model plan failed field validation."),
    "invalid_sql": ("查询未通过字段或语法校验。", "The query failed syntax or column validation."),
    "query_timeout": ("查询超过执行时限，已停止。", "The query exceeded its time limit and was stopped."),
    "query_execution_failed": ("只读查询未能完成，请检查本地数据快照。", "The read-only query could not complete. Check the local data snapshot."),
}
_METRICS = {
    "item_revenue": ("商品成交额", "item revenue"), "aov": ("客单价", "average order value"),
    "order_count": ("订单数", "order count"), "payment_total": ("支付金额", "payment total"),
    "negative_count": ("差评订单数", "negative review count"), "negative_rate": ("差评率", "negative review rate"),
    "reviewed_order_count": ("有效评价订单数", "reviewed order count"),
}
_UNSAFE = re.compile(r"\b(drop|truncate|delete|insert|attach|detach|pragma|install|uninstall)\b|\b(update|alter|create)\s+(?:the\s+)?(?:orders?|tables?|database|set)\b|\b(read_csv|read_parquet|read_text)\s*\(|删除(?:数据|表|所有)|清空(?:数据|表)", re.I)

_CALENDAR_YEAR = re.compile(r"\b(?:for|in|during) (?:the )?calendar year ([12]\d{3})[.!? ]*$", re.I)
_INTERSTATE = re.compile(r"跨州|州际|\b(?:interstate|cross.state)\b", re.I)
_SELLER_ID = re.compile(r"(?:卖家|\bseller(?:\s+id)?)\s*[：:#\x60\x22]?\s*([a-f0-9]{32})(?![a-f0-9])", re.I)
_STATE = r"(?<![A-Za-z0-9])(?:AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RS|RO|RR|SC|SP|SE|TO)(?![A-Za-z0-9])"
_MONTHLY_ORDER_FLOOR = re.compile(
    r"每月(?:均|都)?(?:至少|不少于)有?\s*([1-9]\d{0,8})\s*笔"
    r"|(?:at least|a minimum of)\s+([1-9]\d{0,8})\s+(?:(?:distinct|delivered)\s+)*orders?\s+(?:per month|each month|every month)",
    re.I,
)


def _text(key, en):
    return _MESSAGES[key][int(en)]


def _summary(rows, plan, en):
    first = next(row for row in rows if row[plan.metric] is not None)
    label = _METRICS[plan.metric][int(en)]
    value = first[plan.metric]
    if plan.metric == "negative_rate":
        display = f"{value:.2%}"
    elif plan.metric in {"aov", "item_revenue", "payment_total"}:
        display = f"BRL {value:,.2f}"
    else:
        display = f"{value:,}"
    if plan.dimension == "total":
        if plan.metric == "aov" and "item_revenue" in first:
            inputs = f"BRL {first['item_revenue']:,.2f} / {first['order_count']:,}"
            return (f"Average order value is {display} per order ({inputs} delivered orders)." if en else
                    f"客单价为 {display}/单（{inputs} 笔已交付订单）。")
        return f"{label.capitalize()} is {display}." if en else f"{label}为 {display}。"
    group = first[plan.dimension]
    if en:
        return f"Returned {len(rows)} groups. For {group}, {label} is {display}."
    return f"返回 {len(rows)} 个分组。{group} 的{label}为 {display}。"


def _investigate(db, plan, left, right, out, en, *, include_sensitivity=False):
    from .stats import investigate

    if any((plan.metric, plan.state, plan.category, plan.delivery_group, plan.sort, plan.limit,
            plan.status != "delivered", plan.dimension != "total")):
        raise ValueError("unsupported_investigation_scope")
    if left and right and left >= right:
        out.update(status="insufficient_data", answer=_text("insufficient_data", en))
        return
    started = perf_counter()
    out["evidence"]["generated_sql"] = True
    grains = ("timestamp", "day") if include_sensitivity or plan.grain == "both" else (plan.grain,)
    try:
        comparisons = [investigate(db, start=left, end=right, grain=grain) for grain in grains]
    except duckdb.Error:
        raise QueryError("query_execution_failed") from None
    for comparison in comparisons:
        comparison["groups"] = [{"group": name, **values} for name, values in comparison["groups"].items()]
    stat = comparisons[0]
    out["evidence"]["statistics_ms"] = round((perf_counter() - started) * 1000, 2)
    out["evidence"]["sql_success"] = True
    groups = stat["groups"]
    out["evidence"].update(sql=stat["sql"], filters=dict(stat["filters"], status="delivered"), grain=stat["grain"], row_count=len(groups),
                           metric_ids=["negative_rate", "risk_difference"], statistics={
                               k: stat[k] for k in ("risk_difference", "ci95", "p_value", "test", "exclusions", "limitations", "exclusions_sql")
                           })
    ok = stat["status"] == "completed"
    if ok:
        effect = stat["risk_difference"] * 100
        answer = (f"The late group’s negative review rate differs from the on-time group’s by {effect:+.2f} percentage points. This observational comparison cannot establish causation." if en else
                  f"延迟组差评率比准时组相差 {effect:+.2f} 个百分点。该观察性比较不能确立因果关系。")
    else:
        answer = _text("insufficient_data", en)
    if len(comparisons) > 1:
        out["investigations"] = comparisons
        out["evidence"]["comparison_grains"] = list(grains)
        effect = comparisons[1]["risk_difference"]
        if effect is not None:
            answer += (f" Using calendar dates, the gap is {100 * effect:+.2f} percentage points." if en
                       else f" 按自然日比较，相差 {100 * effect:+.2f} 个百分点。")
    out.update(status="ok" if ok else "insufficient_data", table=groups, answer=answer)


def _run_skill(db, slug, left, right, out, **options):
    evidence = out["evidence"]
    spec = skills.SKILLS[slug]
    evidence.update(skill_id=slug, scope=spec["scope"], steps=spec["steps"], execution="local_skill",
                    skill_version="1.1", filters={"start": left, "end": right})
    if left and right and left >= right:
        out.update(status="insufficient_data", answer="The requested purchase-date ranges do not overlap.")
        return
    started = perf_counter()
    try:
        result = skills.run(db, slug, left, right, **options)
    except duckdb.Error:
        raise QueryError("query_execution_failed") from None
    table = result.pop("table")
    status = result.pop("status", "ok" if table else "insufficient_data")
    answer = result.pop("answer")
    if evidence["language"] != "en":
        # Skill conclusions are written in English; the table and evidence are language-neutral.
        answer = "该技能的文字结论暂为英文，表格和证据可直接查看。" + answer
    out.update(status=status, answer=answer, table=table)
    evidence["filters"].update(result.pop("filters", {}))
    has_sql = bool(result.get("sql"))
    evidence.update(**result, generated_sql=has_sql, sql_success=has_sql, row_count=len(table),
                    sql_ms=round((perf_counter()-started)*1000, 2))
    if status == "insufficient_data":
        evidence["scope_reason"] = "no_eligible_sample"


def _comparison_outside_controls(args, periods, controls):
    ui_start, ui_end = controls
    if not (ui_start or ui_end):
        return False
    windows = [(periods.get("prior_start"), periods.get("prior_end"))]
    for prefix in ("comparison", "cohort"):
        windows.append((args.get(f"{prefix}_start"), args.get(f"{prefix}_end")))
    return any((start and ui_start and start < ui_start) or (end and ui_end and end > ui_end)
               for start, end in windows)


SPARSE_ORDERS = 30


def _sparse_period_note(rows, en):
    """Name monthly rows whose order base is too small for a rate to mean much (e.g. 15/16 canceled)."""
    sparse = [r for r in rows if isinstance(r.get("month"), str) and isinstance(r.get("total_orders"), int)
              and r["total_orders"] < SPARSE_ORDERS]
    if not sparse:
        return None
    months = ", ".join(f"{r['month'][:7]} ({r['total_orders']})" for r in sparse)
    return (f"Fewer than {SPARSE_ORDERS} recorded orders in {months}; rates for these months are not representative."
            if en else f"{months} 的订单不足 {SPARSE_ORDERS} 笔（括号内为订单数），这些月份的比率不具代表性。")


def _run_analysis(db, plan, left, right, out, en, controls):
    from .analytical_queries import OPERATIONS

    parameters, compile_query, _ = OPERATIONS[plan.operation]
    args = parameters.model_validate(plan.arguments)
    sql, metadata = compile_query(args, left, right)
    evidence = out["evidence"]
    charts = metadata.pop("charts", [])
    summary = metadata.pop("summary", None)
    status = metadata.pop("status", "delivered")
    parameters = args.model_dump(mode="json", exclude_none=True)
    evidence["filters"].update(operation=plan.operation, **parameters)
    evidence["filters"].update(metadata.pop("filters", {}))
    evidence["filters"]["status"] = status
    if _comparison_outside_controls(parameters, metadata.get("comparison_periods", {}), controls):
        evidence.update(scope_reason="comparison_outside_date_controls", date_controls={"start": controls[0], "end": controls[1]})
        answer = ("The comparison needs purchase dates outside the selected date controls. Widen the controls to include both periods."
                  if en else "对比期超出了所选下单日期范围。请扩大日期范围，使其涵盖两个期间。")
        out.update(status="clarification_required", answer=answer)
        return
    evidence.update(metadata, generated_sql=True, execution="compiled_analysis")
    result = execute_compiled(db, sql)
    rows = result["rows"]
    evidence.update(sql=result["sql"], sql_success=True, row_count=len(rows), sql_ms=result["sql_ms"],
                    truncated=result["truncated"])
    if result["truncated"]:
        evidence["warnings"].append("Only the first 1,000 rows are shown." if en else "仅显示前 1,000 行。")
    if note := _sparse_period_note(rows, en):
        evidence["warnings"].insert(0, note)
    if not rows:
        evidence["scope_reason"] = "no_matching_rows"
        out.update(status="insufficient_data", answer=_text("insufficient_data", en))
        return
    if charts:
        out["charts"] = charts
        if len(charts) == 1:
            out["chart"] = {k: v for k, v in charts[0].items() if k != "unit"}
    message = f"Returned {len(rows):,} rows for the requested analysis." if en else f"已返回 {len(rows):,} 行分析结果。"
    out.update(status="ok", answer=summary if summary and en else message, table=rows)


def _outside_snapshot(coverage, left, right, out, en):
    first, last = coverage.get("start"), coverage.get("end")
    if first and last and ((left and left > last) or (right and right <= first)):
        out["evidence"].update(scope_reason="outside_snapshot", snapshot_purchase_coverage=coverage)
        message = (f"The requested dates fall outside this snapshot's observed purchases ({first} to {last}, inclusive)."
                   if en else f"所请求的日期超出快照的下单记录范围（{first} 至 {last}，含首尾）。")
        out.update(status="insufficient_data", answer=message)
        return True
    return False


def _model_reply(question, variant, left, right, skill_id, correction, deadline, evidence):
    attempts = evidence.setdefault("model_attempts", [])
    for kind in ("schema_repair" if correction else "initial", "connection_retry"):
        started = perf_counter()
        remaining = deadline - started
        if remaining <= 0:
            raise model.ModelError("model_timeout")
        trace = {"kind": kind}
        attempts.append(trace)
        try:
            reply = model.complete(question, variant, left, right, correction=correction,
                                   selected_skill=skill_id, timeout=remaining, trace=trace)
            trace["outcome"] = "ok"
            return reply
        except model.ModelError as error:
            trace["outcome"] = str(error)
            if (kind == "connection_retry" or trace.get("stage") != "connect"
                    or any(a["kind"] == "connection_retry" for a in attempts)
                    or deadline - perf_counter() <= 1):
                raise
        finally:
            trace["elapsed_ms"] = round((perf_counter() - started) * 1000, 2)
            evidence["model_ms"] += trace["elapsed_ms"]
        sleep(0.15)


def _check_explicit_scope(plan, question):
    if plan.intent in {"clarification_required", "rejected"}:
        return
    sellers = {m.lower() for m in _SELLER_ID.findall(question)}
    if sellers and {plan.arguments.get("seller_id")} != sellers:
        raise ValueError("seller_filter_missing")
    if re.search(r"州|\bstates?\b", question, re.I):
        states = set(re.findall(_STATE, question))
    else:
        states = set(re.findall(rf"(?i:\b(?:in|within|to|from)\s+)({_STATE})", question))
    planned = set(plan.arguments.get("states") or [])
    planned.add(plan.arguments.get("state") or plan.state)
    if states - planned:
        raise ValueError("state_filter_missing")
    floor = _MONTHLY_ORDER_FLOOR.search(question)
    if floor and re.search(r"卖家|商家|\bsellers?\b|\bmerchants?\b", question, re.I):
        minimum = int(floor[1] or floor[2])
        if plan.operation != "seller_growth" or plan.arguments.get("minimum_orders", 5) != minimum:
            raise ValueError("monthly_order_floor_missing")


def _run(db, question, chosen, en, left, right, variant, out, skill_id, coverage):
    evidence = out["evidence"]
    evidence["filters"] = {"start": left, "end": right}
    if _UNSAFE.search(question):
        raise Rejected("unsafe_request")
    matched = skills.match(question) if variant == "full" else None
    if skill_id is not None and skill_id != matched:
        out.update(status="clarification_required", answer="Use the skill’s example question and date controls, or submit your own question without a selected skill.")
        return
    if matched and chosen == "demo":
        out["mode"] = "skill"
        evidence.update(model=None, prompt_version=None)
        _run_skill(db, matched, left, right, out)
        return
    direct = chosen == "model" and variant == "direct"
    sql = None
    plan = None
    if chosen == "demo":
        plan = demo_plan(question)
    else:
        deadline = perf_counter() + model.REQUEST_BUDGET
        for attempt in range(2):
            try:
                raw, usage = _model_reply(question, variant, left, right, skill_id, attempt > 0, deadline, evidence)
            except model.ModelError:
                out["usage"] = None
                raise
            if not attempt:
                out["usage"] = usage
            elif out["usage"] and usage:
                out["usage"] = {k: v + usage[k] for k, v in out["usage"].items()}
            else:
                out["usage"] = None
            if isinstance(raw.get("sql"), str) and raw["sql"].strip():
                evidence["generated_sql"] = True
            if direct and raw.get("intent") == "sql" and set(raw) == {"intent", "sql"}:
                sql = validate_sql(raw["sql"])
                break
            if "sql" in raw:
                # An unsafe candidate cannot trigger a repair. Full plans never execute provider SQL.
                validate_sql(raw["sql"])
                raise model.ModelError("invalid_plan")
            try:
                plan = Plan.model_validate(raw)
                if direct and plan.intent not in {"investigation", "clarification_required", "rejected"}:
                    raise model.ModelError("invalid_plan")
                if not direct and skill_id is None:
                    _check_explicit_scope(plan, question)
                if skill_id and plan.intent not in {"clarification_required", "rejected"}:
                    # A button runs one named SOP with the operator's date controls.
                    if (plan.skill_id != skill_id or bounds(plan, left, right) != (left, right)
                            or plan.cross_state_only or plan.delivered_before):
                        raise ValueError("selected_skill_mismatch")
                break
            except ValueError:
                evidence["model_attempts"][-1]["outcome"] = "invalid_plan"
                if attempt or direct:
                    raise model.ModelError("invalid_plan") from None
                evidence["repairs"] = 1
    if plan:
        evidence["plan"] = plan.model_dump(exclude_none=True, exclude_defaults=True)
        if plan.intent != "rejected" and chosen == "model" and not direct and skill_id is None:
            reasons = list(dict.fromkeys([
                *clarifications.missing_data(question), *clarifications.ambiguous_ranking(question, left, right),
                *plan.reasons,
            ]))
            if reasons:
                evidence["clarification_reasons"] = reasons
                if "promotion_attribution_unavailable" in reasons:
                    evidence["scope_reason"] = "promotion_attribution_unavailable"
                out.update(status="clarification_required", answer=clarifications.answer(reasons, en))
                return
        if plan.intent == "clarification_required" and plan.reasons:
            evidence["clarification_reasons"] = plan.reasons
            out.update(status=plan.intent, answer=clarifications.answer(plan.reasons, en))
            return
        if plan.intent in {"rejected", "clarification_required"}:
            out.update(status=plan.intent, answer=_text(plan.intent, en))
            return
        if plan.start and plan.end and plan.start >= plan.end:
            raise model.ModelError("invalid_plan")
        named = _CALENDAR_YEAR.search(question) if chosen == "model" and not direct else None
        if named and len(set(re.findall(r"\b[12]\d{3}\b", question))) == 1:
            year = int(named[1])
            evidence["calendar_year"] = year
            if plan.year is not None and plan.year != year:
                out.update(status="clarification_required", answer=_text("clarification_required", en))
                return
            plan = plan.model_copy(update={"year": year})
        controls = (left, right)
        left, right = bounds(plan, left, right)
        evidence["filters"].update(start=left, end=right)
        if left and right and left >= right:
            evidence["scope_reason"] = "conflicting_date_windows"
            out.update(status="insufficient_data", answer=_text("insufficient_data", en))
            return
        if _outside_snapshot(coverage, left, right, out, en):
            return
        if plan.intent == "skill":
            options = {}
            if plan.skill_id == "fulfillment" and (plan.cross_state_only or (skill_id is None and _INTERSTATE.search(question))):
                options["cross_state_only"] = True
            if plan.delivered_before:
                options["delivered_before"] = plan.delivered_before
            _run_skill(db, plan.skill_id, left, right, out, **options)
            return
        if plan.intent == "investigation":
            _investigate(db, plan, left, right, out, en, include_sensitivity=not direct and "grain" not in plan.model_fields_set)
            return
        if plan.intent == "analysis":
            _run_analysis(db, plan, left, right, out, en, controls)
            return
        aov_inputs = chosen == "model" and not direct and plan.metric == "aov"
        sql, filters = compile_plan(plan, left, right, aov_inputs=aov_inputs)
        evidence.update(filters=filters, metric_ids=[plan.metric], grain=plan.dimension)
        if aov_inputs:
            evidence["metric_ids"] += ["item_revenue", "order_count"]
            evidence["units"] = {"aov": "BRL/order", "item_revenue": "BRL", "order_count": "orders"}
        if plan.metric in {"item_revenue", "aov", "payment_total"}:
            evidence["currency"] = "BRL"
    evidence["generated_sql"] = True
    result = execute(db, sql)
    evidence["sql_success"] = True
    rows = result["rows"]
    evidence.update(sql=result["sql"], row_count=len(rows), truncated=result["truncated"], sql_ms=result["sql_ms"])
    if result["truncated"]:
        evidence["warnings"].append("Only the first 1,000 rows are shown." if en else "仅显示前 1,000 行。")
    if note := _sparse_period_note(rows, en):
        evidence["warnings"].insert(0, note)
    if not rows or (plan and all(row[plan.metric] is None for row in rows)):
        evidence["scope_reason"] = "no_matching_rows"
        out.update(status="insufficient_data", answer=_text("insufficient_data", en))
        return
    if direct:
        msg = f"Returned {len(rows)} rows." if en else f"查询返回 {len(rows)} 行。"
    else:
        msg = _summary(rows, plan, en)
        if plan.dimension != "total":
            out["chart"] = {"type": "line" if plan.dimension == "month" else "bar", "x": plan.dimension, "y": plan.metric}
    if plan and aov_inputs:
        dimensions = () if plan.dimension == "total" else (plan.dimension,)
        evidence["calculation_inputs"] = [{key: row[key] for key in (*dimensions, "item_revenue", "order_count")} for row in rows]
        rows = [{key: row[key] for key in (*dimensions, "aov")} for row in rows]
    out.update(status="ok", answer=msg, table=rows)


def ask(db: Path, question: str, *, mode="auto", language="en", start=None, end=None, variant="full", skill_id=None, coverage=None):
    began = perf_counter()
    configured = model_status()
    chosen = configured["mode"] if mode == "auto" else mode
    en = language == "en"
    evidence = {"sql": None, "filters": {}, "metric_ids": [], "grain": None, "row_count": 0, "truncated": False,
                "generated_sql": False, "sql_success": False, "warnings": [], "language": language, "variant": variant, "repairs": 0, "model_ms": 0, "sql_ms": None,
                "model": configured["model"] if chosen == "model" else None,
                "prompt_version": ("demo-1" if chosen == "demo" else model.DIRECT_VERSION if variant == "direct" else model.PROMPT_VERSION)}
    out = {"status": "error", "mode": chosen, "answer": "", "table": [], "chart": None, "evidence": evidence, "usage": None}
    try:
        if chosen not in {"demo", "model"} or variant not in {"direct", "full"} or language not in {"zh", "en"}:
            raise ValueError("unsupported_option")
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1500:
            raise ValueError("invalid_question")
        left, right = iso_day(start), iso_day(end)
        if left and right and left >= right:
            raise ValueError("invalid_period")
        _run(db, question.strip(), chosen, en, left, right, variant, out, skill_id, coverage or {})
    except Rejected as error:
        evidence["error_code"] = str(error)
        out.update(status="rejected", answer=_text("rejected", en))
    except InvalidSQL as error:
        evidence["error_code"] = str(error)
        out["answer"] = _text("invalid_sql", en)
    except (model.ModelError, QueryError) as error:
        evidence["error_code"] = str(error)
        out["answer"] = _text(str(error), en)
    except ValueError:
        out.update(status="clarification_required", answer=_text("clarification_required", en))
    definitions = {metric["id"]: metric["definition"] for metric in METRICS}
    if evidence.get("execution") == "compiled_analysis" and "aov" in evidence["metric_ids"]:
        definitions["aov"] = "Delivered item revenue divided by distinct delivered orders in the selected group."
    definitions["units"] = "Number of delivered item lines in the selected group."
    if evidence["filters"].get("status", "delivered") != "delivered":
        definitions["order_count"] = "Distinct orders in the selected status by purchase date."
    evidence["metric_definitions"] = {key: definitions[key] for key in evidence["metric_ids"] if key in definitions}
    out["timing_ms"] = round((perf_counter() - began) * 1000, 2)
    out["estimated_cost_usd"] = model.cost_usd(out["usage"])
    return out
