"""Typed aggregates and comparisons over the order and item facts."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

from .advanced_analytics import OPERATIONS as ADVANCED_OPERATIONS

State = Annotated[str, Field(pattern=r"^[A-Z]{2}$")]
Seller = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Limit = Annotated[StrictInt, Field(ge=1, le=1000)]
Metric = Literal["item_revenue", "freight_total", "payment_total", "order_count", "aov", "units"]
UNITS = {"item_revenue": "BRL", "freight_total": "BRL", "payment_total": "BRL",
         "order_count": "orders", "aov": "BRL/order", "units": "items", "share": "fraction"}


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SalesMetrics(Arguments):
    metrics: list[Metric] = Field(min_length=1, max_length=6)
    dimension: Literal["total", "month", "state", "city", "category", "seller", "product"] = "total"
    state: State | None = None
    seller_id: Seller | None = None
    limit: Limit | None = None
    include_share: bool = False

    @model_validator(mode="after")
    def matching_scope(self):
        item_scope = self.dimension in {"category", "seller", "product"} or self.seller_id
        if len(set(self.metrics)) != len(self.metrics):
            raise ValueError("Duplicate measures")
        if item_scope and "payment_total" in self.metrics:
            raise ValueError("Payments have no item attribution")
        if self.include_share and (
            self.dimension not in {"state", "city", "category", "seller", "product"}
            or len(self.metrics) != 1
            or self.metrics[0] not in {"order_count", "item_revenue", "units", "freight_total"}
            or self.metrics[0] == "order_count" and self.dimension in {"category", "seller", "product"}
        ):
            raise ValueError("A share requires a single additive measure")
        return self


class OrderStatus(Arguments):
    dimension: Literal["total", "month"] = "total"


class PeriodComparison(Arguments):
    comparison_start: date
    comparison_end: date
    state: State | None = None

    @model_validator(mode="after")
    def ordered_period(self):
        if self.comparison_start >= self.comparison_end:
            raise ValueError("Invalid comparison period")
        return self


class StateMonthly(Arguments):
    states: list[State] = Field(min_length=2, max_length=8)

    @field_validator("states")
    @classmethod
    def distinct_states(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Duplicate states")
        return values


def _period(start, end, field="purchased_at"):
    conditions = []
    if start:
        conditions.append(f"{field} >= DATE '{start}'")
    if end:
        conditions.append(f"{field} < DATE '{end}'")
    return conditions


def _calendar(start, end):
    if not start or not end:
        raise ValueError("The monthly calendar needs a start and an end date")
    first, stop = date.fromisoformat(start), date.fromisoformat(end)
    if (stop.year - first.year) * 12 + stop.month - first.month > 120:
        raise ValueError("The requested calendar spans more than 120 months")
    return f"""SELECT month::DATE AS month FROM generate_series(
        date_trunc('month', DATE '{start}'),
        date_trunc('month', DATE '{end}' - 1), INTERVAL '1 month') AS months(month)"""


def sales_metrics(args, start, end):
    metrics = args.metrics.copy()
    if "aov" in metrics:
        metrics = list(dict.fromkeys([*(m for m in metrics if m != "aov"), "item_revenue", "order_count", "aov"]))
    by = args.dimension
    item_scope = by in {"category", "seller", "product"} or args.seller_id
    source = "category_sales AS facts" if item_scope else "order_summary AS facts"
    joins = {"city": " LEFT JOIN customers USING (customer_id)" if not item_scope
             else " JOIN orders USING (order_id) LEFT JOIN customers USING (customer_id)",
             "seller": " JOIN sellers USING (seller_id)"}
    key = {
        "total": "", "month": "date_trunc('month', purchased_at)::DATE AS month",
        "state": "facts.state AS state", "city": "coalesce(customer_city, 'unknown') AS city",
        "category": "category", "seller": "seller_id, seller_state", "product": "product_id, category",
    }[by]
    alias = {"seller": "seller_id", "product": "product_id"}.get(by, by)
    conditions = _period(start, end)
    if not item_scope:
        conditions.append("status = 'delivered'")
    if args.state:
        conditions.append(f"facts.state = '{args.state}'")
    if args.seller_id:
        conditions.append(f"seller_id = '{args.seller_id}'")
    if by == "month":
        conditions.append("purchased_at IS NOT NULL")
    if by == "product":
        conditions.append("product_id IS NOT NULL")
    sums = {
        "item_revenue": "sum(item_revenue)", "payment_total": "sum(payment_total)",
        "freight_total": f"sum({'freight_value' if item_scope else 'freight_total'})",
        "order_count": "count(DISTINCT facts.order_id)", "units": "count(*)" if item_scope else "sum(item_count)",
        "aov": "sum(item_revenue) / nullif(count(DISTINCT facts.order_id), 0)",
    }
    columns = [f"{sums[metric]} AS {metric}" for metric in metrics]
    sql = "SELECT " + ", ".join(([key] if key else []) + columns)
    sql += f" FROM {source}" + joins.get(by, "")
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " GROUP BY ALL" if key else " HAVING count(*) > 0"
    if args.include_share:
        metric = args.metrics[0]
        sql = f"SELECT *, {metric} / nullif(sum({metric}) OVER (), 0) AS share FROM ({sql}) AS market"
    if key:
        sql += f" ORDER BY {alias}" if by == "month" else f" ORDER BY {args.metrics[0]} DESC, {alias}"
    if args.limit:
        sql += f" LIMIT {args.limit}"
    units = {metric: UNITS[metric] for metric in metrics}
    if args.include_share:
        units["share"] = UNITS["share"]
    charts = [{"type": "line" if by == "month" else "bar", "x": alias, "y": m, "unit": UNITS[m]} for m in args.metrics] if key else []
    return sql, {"grain": by, "status": "delivered", "units": units, "metric_ids": metrics, "charts": charts}


def order_status(args, start, end):
    where = " AND ".join(_period(start, end)) or "TRUE"
    series = args.dimension == "month"
    group = "date_trunc('month', purchased_at)::DATE AS month, " if series else ""
    sql = f"""SELECT {group}count(*) AS total_orders,
        count(*) FILTER (WHERE status = 'delivered') AS delivered_orders,
        count(*) FILTER (WHERE status = 'canceled') AS canceled_orders,
        canceled_orders / nullif(total_orders, 0) AS cancel_rate,
        min(purchased_at)::DATE AS first_observed, max(purchased_at)::DATE AS last_observed
        FROM order_summary WHERE {where}"""
    if series:
        sql = f"""WITH calendar AS ({_calendar(start, end)}), counts AS ({sql} GROUP BY month)
        SELECT calendar.month, coalesce(total_orders, 0) AS total_orders,
            coalesce(delivered_orders, 0) AS delivered_orders, coalesce(canceled_orders, 0) AS canceled_orders,
            cancel_rate, first_observed, last_observed
        FROM calendar LEFT JOIN counts USING (month) ORDER BY calendar.month"""
    units = {"total_orders": "orders", "delivered_orders": "orders", "canceled_orders": "orders", "cancel_rate": "fraction"}
    return sql, {"grain": args.dimension, "status": "all", "units": units, "warnings": [
        "Cancellation rate divides recorded canceled orders by all recorded orders in each purchase period. First and last observed purchases help identify partial or sparse months.",
    ]}


def period_comparison(args, start, end):
    if not start or not end:
        raise ValueError("The current comparison period needs a start and end")
    current = " AND ".join(_period(start, end))
    previous = " AND ".join(_period(args.comparison_start, args.comparison_end))
    state = f" AND state = '{args.state}'" if args.state else ""
    sql = f"""SELECT DATE '{args.comparison_start}' AS comparison_start, DATE '{args.comparison_end}' AS comparison_end,
        DATE '{start}' AS current_start, DATE '{end}' AS current_end,
        coalesce(sum(item_revenue) FILTER (WHERE {previous}), 0) AS comparison_revenue,
        coalesce(sum(item_revenue) FILTER (WHERE {current}), 0) AS current_revenue,
        current_revenue - comparison_revenue AS revenue_change,
        revenue_change / nullif(comparison_revenue, 0) AS revenue_growth
        FROM order_summary WHERE status = 'delivered'{state}
        AND (({previous}) OR ({current})) HAVING count(*) > 0"""
    return sql, {"grain": "two purchase periods", "status": "delivered",
                 "units": {"comparison_revenue": "BRL", "current_revenue": "BRL", "revenue_change": "BRL", "revenue_growth": "fraction"}}


def state_monthly(args, start, end):
    calendar = _calendar(start, end)
    where = " AND ".join(_period(start, end))
    columns = ", ".join(
        f"""coalesce(sum(facts.item_revenue) FILTER (WHERE facts.state = '{state}'), 0) AS "{state.lower()}" """
        for state in args.states
    )
    sql = f"""WITH calendar AS ({calendar}), facts AS (
        SELECT state, item_revenue, date_trunc('month', purchased_at)::DATE AS month
        FROM order_summary WHERE status = 'delivered' AND {where})
        SELECT calendar.month, {columns}
        FROM calendar LEFT JOIN facts USING (month) GROUP BY calendar.month ORDER BY calendar.month"""
    units = {state.lower(): "BRL" for state in args.states}
    charts = [{"type": "line", "x": "month", "y": state.lower(), "unit": "BRL"} for state in args.states]
    return sql, {"grain": "purchase month by destination state", "status": "delivered", "units": units, "charts": charts}


OPERATIONS = {
    "sales_metrics": (SalesMetrics, sales_metrics, "Delivered totals or ranks for several measures, AOV with inputs, count or money by destination, seller or product."),
    "order_status": (OrderStatus, order_status, "All, delivered and canceled orders together, or canceled share by purchase month (set dimension=month)."),
    "period_comparison": (PeriodComparison, period_comparison, "Compare delivered merchandise revenue in two explicit purchase periods, including change and growth."),
    "state_monthly": (StateMonthly, state_monthly, "Monthly BRL merchandise revenue in a wide table by destination states, including zero-sales months."),
    **ADVANCED_OPERATIONS,
}


def routing_catalog():
    def describe(field):
        schema = field.get("items", field)
        schema = next((option for option in schema.get("anyOf", [schema]) if option.get("type") != "null"), schema)
        choices = schema.get("enum")
        allowed = "|".join(choices) if choices else schema.get("format", schema.get("type", "value"))
        return f"[{allowed}]" if "items" in field else allowed

    descriptions = []
    for key, (args, _, purpose) in OPERATIONS.items():
        schema = args.model_json_schema()
        required = set(schema.get("required", ()))
        fields = ", ".join(
            f"{name}{'*' if name in required else ''}={describe(field)}" for name, field in schema["properties"].items()
        )
        descriptions.append(f"{key}({fields}): {purpose}")
    return "\n".join(descriptions)
