"""Named analysis queries over the local Olist snapshot.

Every query shape lives here. The planner selects a registered shape and supplies
its typed parameters; it never supplies SQL.
"""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Text = Annotated[str, StringConstraints(min_length=1, max_length=120, strip_whitespace=True)]
State = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")]
Limit = Annotated[int, Field(strict=True, ge=1, le=100)]
Positive = Annotated[int, Field(strict=True, ge=1)]
Share = Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]


class Parameters(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Ranking(Parameters):
    limit: Limit = 10


class TwoPeriods(Parameters):
    comparison_start: date | None = None
    comparison_end: date | None = None

    @model_validator(mode="after")
    def comparison_window(self):
        if (self.comparison_start is None) != (self.comparison_end is None):
            raise ValueError("Specify both comparison_start and comparison_end")
        if self.comparison_start and self.comparison_start >= self.comparison_end:
            raise ValueError("The comparison start must precede the exclusive end")
        return self


class CategoryChange(TwoPeriods):
    change: Literal["units_down", "units_up_revenue_down"]
    limit: Limit | None = None


class CategoryConcentration(Parameters):
    minimum_share: Share = 0.5


class RegionRank(Ranking):
    state: State


class BuyerCohort(Parameters):
    cohort_start: date
    cohort_end: date


class SellerGrowth(Parameters):
    seller_id: Text | None = None
    minimum_orders: Positive = 5
    limit: Limit | None = None


class Seller(Parameters):
    seller_id: Text


class SellerProducts(TwoPeriods, Seller):
    mode: Literal["top", "contribution"] = "top"
    limit: Limit | None = None


class SellerService(Parameters):
    seller_id: Text | None = None
    benchmark: bool = False
    revenue_rank_limit: Limit | None = None
    attribution: Literal["single_seller", "participating"] = "single_seller"
    platform_attribution: Literal["single_seller", "all_delivered"] | None = None

    @model_validator(mode="after")
    def seller_or_revenue_rank(self):
        if (self.seller_id is None) == (self.revenue_rank_limit is None):
            raise ValueError("Specify one seller_id or a revenue_rank_limit")
        return self


class DeliveryDuration(Parameters):
    duration: Literal["elapsed", "calendar"] = "elapsed"
    percentile_method: Literal["continuous", "discrete"] = "continuous"


class ProductReviewRate(Ranking):
    minimum_reviews: Positive = 100


class LateOrderDetails(RegionRank):
    minimum_days: Positive = 7


class PaymentInstallments(Parameters):
    method: Literal["credit_card", "debit_card", "voucher", "boleto", "not_defined"] = "credit_card"
    minimum_installments: Positive = 6


class Reconciliation(Parameters):
    order_id: Text | None = None


class ItemUnitRank(Ranking):
    entity: Literal["product", "seller"]
    categories: Annotated[list[Text], Field(min_length=1, max_length=20)] | None = None
    per_category: bool = False


def quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def within(column, start, end):
    parts = []
    if start:
        parts.append(f"{column} >= DATE {quote(start)}")
    if end:
        parts.append(f"{column} < DATE {quote(end)}")
    return " AND ".join(parts) or "TRUE"


def limited(limit):
    return f"LIMIT {limit}" if limit is not None else ""


def month_window(start, end, *, maximum=120):
    if not start or not end:
        raise ValueError("Specify a complete month window")
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    count = (last.year - first.year) * 12 + last.month - first.month
    if first.day != 1 or last.day != 1 or not 1 <= count <= maximum:
        raise ValueError("Specify whole calendar months in a bounded window")
    return first, last, count


def comparison_periods(args, start, end):
    if args.comparison_start:
        if not start or not end or args.comparison_end > date.fromisoformat(start):
            raise ValueError("Use separate prior and current purchase windows")
        return str(args.comparison_start), str(args.comparison_end), start, end

    first, last, count = month_window(start, end, maximum=2)
    if count == 2:
        change = date(last.year - (last.month == 1), last.month - 1 or 12, 1)
        return str(first), str(change), str(change), str(last)
    prior = date(first.year - (first.month == 1), first.month - 1 or 12, 1)
    return str(prior), str(first), str(first), str(last)


def comparison_metadata(periods):
    prior_start, prior_end, start, end = periods
    return dict(prior_start=prior_start, prior_end=prior_end, current_start=start, current_end=end)


def category_change(args, start, end):
    periods = comparison_periods(args, start, end)
    prior_start, prior_end, current_start, current_end = periods
    prior = within("purchased_at", prior_start, prior_end)
    current = within("purchased_at", current_start, current_end)
    predicate = {
        "units_down": "unit_change < 0",
        "units_up_revenue_down": "unit_change > 0 AND revenue_change < 0",
    }[args.change]
    order = "unit_change, category" if args.change == "units_down" else "category"
    return f"""WITH category_totals AS (
        SELECT category,
               count(*) FILTER (WHERE {prior}) AS prior_units,
               count(*) FILTER (WHERE {current}) AS units,
               coalesce(sum(item_revenue) FILTER (WHERE {prior}), 0) AS prior_item_revenue,
               coalesce(sum(item_revenue) FILTER (WHERE {current}), 0) AS item_revenue,
               count(DISTINCT seller_id) FILTER (WHERE {current}) AS active_sellers
        FROM category_sales WHERE ({prior}) OR ({current})
        GROUP BY category
    ), changes AS (
        SELECT *, units - prior_units AS unit_change,
               item_revenue - prior_item_revenue AS revenue_change,
               prior_item_revenue / nullif(prior_units, 0) AS prior_unit_price,
               item_revenue / nullif(units, 0) AS unit_price
        FROM category_totals
    )
    SELECT *, DATE {quote(prior_start)} AS prior_period_start, DATE {quote(current_start)} AS period_start
    FROM changes WHERE {predicate}
    ORDER BY {order} {limited(args.limit)}""", {
        "grain": "category",
        "units": dict(item_revenue="BRL", prior_item_revenue="BRL", revenue_change="BRL",
                      unit_price="BRL/unit", prior_unit_price="BRL/unit", units="units", prior_units="units"),
        "comparison_periods": comparison_metadata(periods),
        "warnings": ["Unit counts use delivered item lines; prices exclude freight. Active sellers are distinct in the current period."],
    }


def category_seller_concentration(args, start, end):
    return f"""WITH seller_sales AS (
        SELECT category, seller_id, sum(item_revenue) AS seller_revenue
        FROM category_sales WHERE {within('purchased_at', start, end)}
        GROUP BY category, seller_id
    ), category_sums AS (
        SELECT category, sum(seller_revenue) AS category_revenue
        FROM seller_sales GROUP BY category
    ), shares AS (
        SELECT category, seller_id, seller_revenue, category_revenue,
               seller_revenue / nullif(category_revenue, 0) AS share,
               row_number() OVER (PARTITION BY category ORDER BY seller_revenue DESC, seller_id) AS rank
        FROM seller_sales JOIN category_sums USING (category)
        JOIN sellers USING (seller_id)
    )
    SELECT category, seller_id, seller_revenue, category_revenue, share
    FROM shares WHERE rank = 1 AND seller_revenue > category_revenue * {args.minimum_share}
    ORDER BY share DESC, category""", {
        "grain": "category and leading seller",
        "units": dict(seller_revenue="BRL", category_revenue="BRL", share="fraction"),
        "warnings": ["The category denominator includes the full delivered item revenue, including items without a known seller."],
    }


def regional_category_rank(args, start, end):
    return f"""WITH totals AS (
        SELECT category, sum(item_revenue) AS platform_item_revenue,
               sum(item_revenue) FILTER (WHERE state = {quote(args.state)}) AS region_item_revenue
        FROM category_sales WHERE {within('purchased_at', start, end)}
        GROUP BY category
    ), platform AS (
        SELECT *, row_number() OVER (ORDER BY platform_item_revenue DESC, category) AS platform_rank
        FROM totals
    )
    SELECT {quote(args.state)} AS state, category, region_item_revenue, platform_item_revenue,
           row_number() OVER (ORDER BY region_item_revenue DESC, category) AS region_rank, platform_rank
    FROM platform WHERE region_item_revenue IS NOT NULL
    ORDER BY region_rank LIMIT {args.limit}""", {
        "grain": "category",
        "units": dict(region_item_revenue="BRL", platform_item_revenue="BRL"),
        "warnings": ["The regional rank uses customer destination; platform rank uses all destinations in the same period."],
    }


BUYER_ORDERS = """SELECT customer_unique_id AS buyer_id, order_purchase_timestamp AS purchased
    FROM orders JOIN customers USING (customer_id)
    WHERE order_status = 'delivered' AND customer_unique_id IS NOT NULL
      AND order_purchase_timestamp IS NOT NULL"""
FIRST_ORDER = """SELECT buyer_id, min(purchased) AS first_purchase FROM buyer_orders GROUP BY buyer_id"""


def buyer_activity(_args, start, end):
    return f"""WITH buyer_orders AS ({BUYER_ORDERS}), first_order AS ({FIRST_ORDER})
    SELECT date_trunc('month', purchased)::DATE AS month,
           count(DISTINCT buyer_id) AS unique_buyers,
           count(DISTINCT buyer_id) FILTER (WHERE {within('first_purchase', start, end)}
               AND date_trunc('month', first_purchase) = date_trunc('month', purchased)) AS first_buyers
    FROM buyer_orders JOIN first_order USING (buyer_id)
    WHERE {within('purchased', start, end)}
    GROUP BY month ORDER BY month""", {
        "grain": "purchase month",
        "units": dict(unique_buyers="buyers", first_buyers="buyers"),
        "warnings": ["Buyer counts use the stable cross-order identity and delivered purchases. First means first observed in the snapshot."],
    }


def buyer_cohort(args, start, end):
    cohort_start, cohort_end = str(args.cohort_start), str(args.cohort_end)
    if not start or not end or not cohort_start < cohort_end <= start:
        raise ValueError("Specify a first-purchase cohort followed by a separate repeat-purchase window")
    return f"""WITH buyer_orders AS ({BUYER_ORDERS}), first_order AS ({FIRST_ORDER}),
    repeat_buyers AS (
        SELECT DISTINCT buyer_id FROM buyer_orders WHERE {within('purchased', start, end)}
    )
    SELECT DATE {quote(cohort_start)} AS cohort_start, DATE {quote(cohort_end)} AS cohort_end,
           DATE {quote(start)} AS repeat_start, DATE {quote(end)} AS repeat_end,
           count(*) AS cohort_buyers, count(repeat_buyers.buyer_id) AS repeat_buyers
    FROM first_order LEFT JOIN repeat_buyers USING (buyer_id)
    WHERE {within('first_purchase', cohort_start, cohort_end)}""", {
        "grain": "first delivered-purchase cohort",
        "units": dict(cohort_buyers="buyers", repeat_buyers="buyers"),
        "warnings": ["Both counts deduplicate by the cross-order buyer ID; the first delivered purchase is found across the whole snapshot."],
    }


def seller_growth(args, start, end):
    first, last, months = month_window(start, end, maximum=12)
    if months < 2:
        raise ValueError("Seller growth requires at least two whole months")
    period = within("purchased_at", start, end)
    if args.seller_id is not None:
        return f"""WITH calendar AS (
            SELECT month::DATE AS month
            FROM generate_series(DATE {quote(first)}, DATE {quote(last)} - INTERVAL '1 month',
                                 INTERVAL '1 month') AS months(month)
        ), sales AS (
            SELECT date_trunc('month', purchased_at)::DATE AS month, sum(item_revenue) AS item_revenue,
                   count(DISTINCT order_id) AS orders, count(*) AS units
            FROM category_sales WHERE seller_id = {quote(args.seller_id)} AND {period}
            GROUP BY month
        ), series AS (
            SELECT month, coalesce(item_revenue, 0) AS item_revenue,
                   coalesce(orders, 0) AS orders, coalesce(units, 0) AS units
            FROM calendar LEFT JOIN sales USING (month)
        ), previous AS (
            SELECT *, lag(item_revenue) OVER (ORDER BY month) AS prior_item_revenue,
                   lag(orders) OVER (ORDER BY month) AS prior_orders FROM series
        )
        SELECT {quote(args.seller_id)} AS seller_id, *,
               item_revenue - prior_item_revenue AS revenue_change, orders - prior_orders AS order_change,
               revenue_change / nullif(prior_item_revenue, 0) AS revenue_growth,
               order_change / nullif(prior_orders, 0) AS order_growth
        FROM previous ORDER BY month""", {
            "grain": "seller and purchase month",
            "units": dict(item_revenue="BRL", revenue_change="BRL", revenue_growth="fraction", order_growth="fraction"),
            "warnings": ["Counts are distinct delivered orders for this seller in each month. Growth ratios have the preceding month as denominator."],
        }

    # Each seller-month enters once. Requiring one eligible row per calendar
    # month catches missing months without building a seller × month cross join.
    month_fields = []
    for index in range(1, months + 1):
        month = f"date_add(DATE {quote(first)}, INTERVAL '{index - 1} month')::DATE"
        month_fields.append(f"max(item_revenue) FILTER (WHERE month = {month}) AS month_{index}_revenue")
        month_fields.append(f"max(orders) FILTER (WHERE month = {month}) AS month_{index}_orders")
    columns = ",\n               ".join(month_fields)
    return f"""WITH sales AS (
        SELECT seller_id, date_trunc('month', purchased_at)::DATE AS month,
               sum(item_revenue) AS item_revenue, count(DISTINCT order_id) AS orders
        FROM category_sales JOIN sellers USING (seller_id)
        WHERE {period} GROUP BY seller_id, month
    ), compared AS (
        SELECT *, lag(item_revenue) OVER (PARTITION BY seller_id ORDER BY month) AS prior_revenue
        FROM sales
    )
    SELECT seller_id, count(*) FILTER (WHERE item_revenue > prior_revenue) AS months_with_growth,
           {columns}
    FROM compared GROUP BY seller_id
    HAVING count(*) = {months} AND min(orders) >= {args.minimum_orders}
       AND months_with_growth = {months - 1}
    ORDER BY seller_id {limited(args.limit)}""", {
        "grain": "seller",
        "units": {f"month_{i}_revenue": "BRL" for i in range(1, months + 1)},
        "warnings": [f"Month 1 is {first:%Y-%m}; subsequent columns follow in calendar order.",
                     f"Requires at least {args.minimum_orders} distinct delivered orders each month and growth at every step."],
    }


def seller_concentration(args, start, end):
    return f"""WITH seller_sales AS (
        SELECT date_trunc('month', purchased_at)::DATE AS month, seller_id, sum(item_revenue) AS seller_revenue
        FROM category_sales WHERE {within('purchased_at', start, end)}
        GROUP BY month, seller_id
    ), market AS (
        SELECT month, sum(seller_revenue) AS market_revenue FROM seller_sales GROUP BY month
    ), ranked AS (
        SELECT *, row_number() OVER (PARTITION BY month ORDER BY seller_revenue DESC, seller_id) AS rank
        FROM seller_sales JOIN sellers USING (seller_id)
    ), top_sellers AS (
        SELECT month, sum(seller_revenue) AS top_seller_revenue, count(*) AS selected_sellers
        FROM ranked WHERE rank <= {args.limit} GROUP BY month
    ), monthly AS (
        SELECT month, coalesce(selected_sellers, 0) AS selected_sellers,
               coalesce(top_seller_revenue, 0) AS top_seller_revenue, market_revenue,
               coalesce(top_seller_revenue, 0) / nullif(market_revenue, 0) AS share
        FROM market LEFT JOIN top_sellers USING (month)
    )
    SELECT *, 100 * (share - lag(share) OVER (ORDER BY month)) AS share_change_pp
    FROM monthly ORDER BY month""", {
        "grain": "purchase month",
        "units": dict(top_seller_revenue="BRL", market_revenue="BRL", share="fraction", share_change_pp="percentage points"),
        "warnings": ["Each month ranks sellers independently. The denominator is that month's platform delivered item revenue."],
    }


def seller_product_mix(args, start, end):
    seller_filter = f"seller_id = {quote(args.seller_id)}"
    if args.mode == "contribution":
        periods = comparison_periods(args, start, end)
        prior_start, prior_end, current_start, current_end = periods
        prior = within("purchased_at", prior_start, prior_end)
        current = within("purchased_at", current_start, current_end)
        return f"""WITH product_sales AS (
            SELECT product_id,
                   coalesce(sum(item_revenue) FILTER (WHERE {prior}), 0) AS prior_item_revenue,
                   coalesce(sum(item_revenue) FILTER (WHERE {current}), 0) AS item_revenue
            FROM category_sales WHERE {seller_filter} AND (({prior}) OR ({current}))
            GROUP BY product_id
        ), changes AS (
            SELECT *, item_revenue - prior_item_revenue AS revenue_change,
                   sum(item_revenue) OVER () - sum(prior_item_revenue) OVER () AS seller_revenue_change
            FROM product_sales
        ), positive AS (
            SELECT * FROM changes
            WHERE product_id IN (SELECT product_id FROM products) AND revenue_change > 0
            ORDER BY revenue_change DESC, product_id {limited(args.limit)}
        ), result AS (
            SELECT * FROM positive
            UNION ALL
            SELECT NULL AS product_id, sum(prior_item_revenue), sum(item_revenue), NULL,
                   max(seller_revenue_change)
            FROM changes WHERE NOT EXISTS (SELECT 1 FROM positive) HAVING count(*) > 0
        )
        SELECT {quote(args.seller_id)} AS seller_id, *
        FROM result ORDER BY revenue_change DESC, product_id""", {
            "grain": "seller and product",
            "units": dict(item_revenue="BRL", prior_item_revenue="BRL", revenue_change="BRL", seller_revenue_change="BRL"),
            "comparison_periods": comparison_metadata(periods),
            "warnings": ["Only positive product contributions are listed. The seller's net change includes all product lines and is shown even when no individual product gained revenue."],
        }
    if args.comparison_start:
        raise ValueError("The comparison window is used only for product contributions")
    limit = args.limit or 5
    return f"""WITH product_sales AS (
        SELECT product_id, sum(item_revenue) AS item_revenue FROM category_sales
        WHERE {seller_filter} AND {within('purchased_at', start, end)}
        GROUP BY product_id
    ), seller_totals AS (
        SELECT sum(item_revenue) AS seller_revenue FROM product_sales
    ), top_products AS (
        SELECT *, row_number() OVER (ORDER BY item_revenue DESC, product_id) AS rank
        FROM product_sales JOIN products USING (product_id) ORDER BY rank LIMIT {limit}
    )
    SELECT {quote(args.seller_id)} AS seller_id, product_id, rank, item_revenue, seller_revenue,
           sum(item_revenue) OVER () AS top_revenue, top_revenue / nullif(seller_revenue, 0) AS top_share
    FROM top_products CROSS JOIN seller_totals ORDER BY rank""", {
        "grain": "seller and product",
        "units": dict(item_revenue="BRL", seller_revenue="BRL", top_revenue="BRL", top_share="fraction"),
        "warnings": ["Top product revenue is divided by all delivered item revenue for the seller."],
    }


def seller_destination_mix(args, start, end):
    return f"""WITH destinations AS (
        SELECT state, count(DISTINCT order_id) AS orders FROM category_sales
        WHERE seller_id = {quote(args.seller_id)} AND {within('purchased_at', start, end)}
        GROUP BY state
    )
    SELECT {quote(args.seller_id)} AS seller_id, *, sum(orders) OVER () AS seller_orders,
           orders / nullif(seller_orders, 0) AS share
    FROM destinations ORDER BY orders DESC, state""", {
        "grain": "seller and customer destination state",
        "units": dict(orders="orders", seller_orders="orders", share="fraction"),
        "warnings": ["Orders are deduplicated before calculating each destination's share of the seller's delivered orders."],
    }


LATEST_REVIEWS = """SELECT order_id, review_score FROM order_reviews
    WHERE review_score BETWEEN 1 AND 5
    QUALIFY row_number() OVER (
        PARTITION BY order_id ORDER BY review_answer_timestamp DESC NULLS LAST,
        review_creation_date DESC NULLS LAST, review_id ASC NULLS LAST, source_row ASC
    ) = 1"""


SERVICE_COUNTS = """count(*) AS delivered_orders, count(is_late) AS timed_orders,
    count(*) FILTER (WHERE is_late) AS late_orders, count(review_score) AS rated_orders,
    count(*) FILTER (WHERE review_score <= 2) AS low_ratings,
    late_orders / nullif(timed_orders, 0) AS late_rate,
    low_ratings / nullif(rated_orders, 0) AS low_rating_rate"""


def seller_service(args, start, end):
    platform_basis = args.platform_attribution or (
        "single_seller" if args.attribution == "single_seller" else "all_delivered"
    )
    period = within("order_purchase_timestamp", start, end)
    owners = """SELECT order_id, min(order_items.seller_id) AS seller_id
        FROM order_items JOIN sample USING (order_id) LEFT JOIN sellers USING (seller_id)
        GROUP BY order_id
        HAVING count(*) = count(sellers.seller_id) AND count(DISTINCT order_items.seller_id) = 1"""
    participating = """SELECT DISTINCT order_id, seller_id FROM order_items
        JOIN sample USING (order_id) JOIN sellers USING (seller_id)"""
    seller_basis = owners if args.attribution == "single_seller" else participating
    ctes = f"""WITH latest_reviews AS ({LATEST_REVIEWS}), sample AS (
        SELECT order_id, order_delivered_customer_date::DATE > order_estimated_delivery_date::DATE AS is_late,
               review_score
        FROM orders LEFT JOIN latest_reviews USING (order_id)
        WHERE order_status = 'delivered' AND {period}
    ), attributed AS ({seller_basis}), seller_metrics AS (
        SELECT seller_id, {SERVICE_COUNTS}
        FROM attributed JOIN sample USING (order_id)
        GROUP BY seller_id
    )"""
    units = dict(low_rating_rate="fraction", late_rate="fraction")
    warnings = [
        "Seller attribution: " + args.attribution.replace("_", " ") + ".",
        "Late means actual delivery calendar date after estimated delivery date, among deliveries with both dates.",
        "Low ratings are 1–2 stars from the latest valid review per order. Each rate uses its own eligible denominator.",
    ]
    if args.seller_id and not args.benchmark:
        return ctes + f"""
        SELECT * FROM seller_metrics WHERE seller_id = {quote(args.seller_id)}""", {
            "grain": "seller", "units": units, "warnings": warnings,
        }

    platform_sample = f"sample JOIN ({owners}) AS single_seller_orders USING (order_id)" if platform_basis == "single_seller" else "sample"
    ctes += f""", market AS (
        SELECT {SERVICE_COUNTS} FROM {platform_sample}
    )"""
    market_fields = """market.timed_orders AS platform_timed_orders, market.late_orders AS platform_late_orders,
        market.rated_orders AS platform_rated_orders, market.low_ratings AS platform_low_ratings,
        market.late_rate AS platform_late_rate, market.low_rating_rate AS platform_low_rating_rate"""
    differences = """100 * (s.late_rate - market.late_rate) AS late_difference_pp,
        100 * (s.low_rating_rate - market.low_rating_rate) AS low_rating_difference_pp"""
    units.update(platform_late_rate="fraction", platform_low_rating_rate="fraction",
                 late_difference_pp="percentage points", low_rating_difference_pp="percentage points")
    warnings.append("Platform attribution: " + platform_basis.replace("_", " ") + ".")
    if args.seller_id:
        return ctes + f"""
        SELECT s.*, {market_fields}, {differences}
        FROM seller_metrics AS s CROSS JOIN market WHERE seller_id = {quote(args.seller_id)}""", {
            "grain": "seller and platform comparison", "units": units, "warnings": warnings,
        }

    ctes += f""", revenue AS (
        SELECT seller_id, sum(item_revenue) AS item_revenue
        FROM category_sales JOIN sellers USING (seller_id)
        WHERE {within('purchased_at', start, end)} GROUP BY seller_id
    ), top_sellers AS (
        SELECT *, row_number() OVER (ORDER BY item_revenue DESC, seller_id) AS revenue_rank
        FROM revenue ORDER BY revenue_rank LIMIT {args.revenue_rank_limit}
    )"""
    units["item_revenue"] = "BRL"
    return ctes + f"""
    SELECT t.revenue_rank, t.item_revenue, s.*, {market_fields}, {differences}
    FROM top_sellers AS t JOIN seller_metrics AS s USING (seller_id) CROSS JOIN market
    WHERE s.late_rate > market.late_rate AND s.low_rating_rate > market.low_rating_rate
    ORDER BY t.revenue_rank""", {
        "grain": "seller and platform comparison", "units": units, "warnings": warnings,
    }


def delivery_duration(args, start, end):
    actual = "order_delivered_customer_date"
    purchased = "order_purchase_timestamp"
    duration = {
        "elapsed": f"epoch({actual} - {purchased}) / 86400.0",
        "calendar": f"{actual}::DATE - {purchased}::DATE",
    }[args.duration]
    percentile = {"continuous": "quantile_cont", "discrete": "quantile_disc"}[args.percentile_method]
    return f"""WITH durations AS (
        SELECT coalesce(customer_state, 'unknown') AS state, {duration} AS days
        FROM orders LEFT JOIN customers USING (customer_id)
        WHERE order_status = 'delivered' AND {actual} >= {purchased}
          AND {within(purchased, start, end)}
    )
    SELECT state, count(*) AS valid_orders, median(days) AS median_days, {percentile}(days, 0.9) AS p90_days
    FROM durations GROUP BY state ORDER BY state""", {
        "grain": "customer destination state",
        "units": dict(median_days="days", p90_days="days", valid_orders="orders"),
        "warnings": [f"Days use {args.duration} time and P90 uses the {args.percentile_method} method.",
                     "The denominator is delivered orders with purchase and actual delivery timestamps in chronological order."],
    }


def product_review_rate(args, start, end):
    return f"""WITH latest_reviews AS ({LATEST_REVIEWS}), attributed AS (
        SELECT order_id, min(order_items.product_id) AS product_id
        FROM order_items LEFT JOIN products USING (product_id)
        GROUP BY order_id
        HAVING count(*) = count(products.product_id) AND count(DISTINCT order_items.product_id) = 1
    ), rated AS (
        SELECT product_id, count(*) AS rated_orders, count(*) FILTER (WHERE review_score <= 2) AS low_ratings
        FROM attributed JOIN orders USING (order_id) JOIN latest_reviews USING (order_id)
        WHERE order_status = 'delivered' AND {within('order_purchase_timestamp', start, end)}
        GROUP BY product_id HAVING count(*) >= {args.minimum_reviews}
    )
    SELECT *, low_ratings / rated_orders AS low_rating_rate
    FROM rated ORDER BY low_rating_rate DESC, product_id LIMIT {args.limit}""", {
        "grain": "product",
        "units": dict(rated_orders="orders", low_ratings="orders", low_rating_rate="fraction"),
        "warnings": ["Each delivered order for one known product contributes its latest valid review. Scores 1–2 are low ratings."],
    }


def late_order_details(args, start, end):
    return f"""WITH latest_reviews AS ({LATEST_REVIEWS}), delivery AS (
        SELECT order_id, order_purchase_timestamp AS purchased_at,
               order_delivered_customer_date::DATE AS delivered_on,
               order_estimated_delivery_date::DATE AS estimated_on,
               delivered_on - estimated_on AS days_late
        FROM orders JOIN customers USING (customer_id)
        WHERE order_status = 'delivered' AND customer_state = {quote(args.state)}
          AND {within('order_purchase_timestamp', start, end)}
    ), ranked AS (
        SELECT *, row_number() OVER (ORDER BY days_late DESC, order_id) AS rank
        FROM delivery WHERE days_late >= {args.minimum_days}
        ORDER BY rank LIMIT {args.limit}
    )
    SELECT ranked.*, review_score, review_score IS NOT NULL AS has_valid_rating
    FROM ranked LEFT JOIN latest_reviews USING (order_id) ORDER BY rank""", {
        "grain": "delivered order",
        "units": dict(days_late="calendar days"),
        "warnings": ["Promised and actual dates use calendar days. Unrated orders remain eligible."],
    }


def payment_breakdown(_args, start, end):
    return f"""SELECT coalesce(payment_type, 'unknown') AS payment_type,
           sum(payment_value) AS payment_total, count(DISTINCT order_id) AS orders
    FROM order_payments JOIN orders USING (order_id)
    WHERE order_status = 'delivered' AND {within('order_purchase_timestamp', start, end)}
    GROUP BY payment_type ORDER BY payment_total DESC NULLS LAST, payment_type""", {
        "grain": "payment method",
        "units": dict(payment_total="BRL", orders="orders"),
        "warnings": ["Each delivered order counts once per payment method and can appear under several methods. Recorded amounts add once per payment sequence."],
    }


def payment_installments(args, start, end):
    return f"""WITH paying_orders AS (
        SELECT order_id, bool_or(payment_installments >= {args.minimum_installments}) AS qualifies
        FROM order_payments JOIN orders USING (order_id)
        WHERE order_status = 'delivered' AND payment_type = {quote(args.method)}
          AND {within('order_purchase_timestamp', start, end)}
        GROUP BY order_id
    )
    SELECT {quote(args.method)} AS payment_type, {args.minimum_installments} AS minimum_installments,
           count(*) AS method_orders, count(*) FILTER (WHERE qualifies) AS matching_orders,
           matching_orders / nullif(method_orders, 0) AS share
    FROM paying_orders""", {
        "grain": "order by payment method",
        "units": dict(method_orders="orders", matching_orders="orders", share="fraction"),
        "warnings": ["An order qualifies when any record of this payment method reaches the installment threshold."],
    }


def order_reconciliation(args, start, end):
    order_filter = f" AND order_id = {quote(args.order_id)}" if args.order_id else ""
    return f"""WITH eligible_items AS (
        SELECT order_id, sum(price) AS item_revenue, sum(freight_value) AS freight_total
        FROM order_items GROUP BY order_id HAVING count(*) >= 2
    ), eligible_payments AS (
        SELECT order_id, sum(payment_value) AS payment_total
        FROM order_payments GROUP BY order_id HAVING count(*) >= 2
    ), selected AS (
        SELECT order_id, item_revenue, freight_total, payment_total
        FROM orders JOIN eligible_items USING (order_id) JOIN eligible_payments USING (order_id)
        WHERE order_status = 'delivered' AND {within('order_purchase_timestamp', start, end)}{order_filter}
        ORDER BY order_id LIMIT 1
    ), records AS (
        SELECT order_id, 'total' AS record_type, 0 AS ordering, NULL::INTEGER AS sequence,
               NULL::VARCHAR AS product_id, NULL::VARCHAR AS payment_type, NULL::INTEGER AS installments,
               item_revenue, freight_total, payment_total
        FROM selected
        UNION ALL
        SELECT order_id, 'item', 1, order_item_id, product_id, NULL, NULL, price, freight_value, NULL
        FROM order_items SEMI JOIN selected USING (order_id)
        UNION ALL
        SELECT order_id, 'payment', 2, payment_sequential, NULL, payment_type, payment_installments,
               NULL, NULL, payment_value
        FROM order_payments SEMI JOIN selected USING (order_id)
    )
    SELECT * EXCLUDE (ordering) FROM records ORDER BY ordering, sequence""", {
        "grain": "one order; item and payment sequences separately",
        "units": dict(item_revenue="BRL", freight_total="BRL", payment_total="BRL"),
        "warnings": ["The chosen delivered order has multiple item lines and payment records. Each subtotal is independently aggregated at its source grain."],
    }


def item_unit_rank(args, start, end):
    key, known_table = {"seller": ("seller_id", "sellers"), "product": ("product_id", "products")}[args.entity]
    period = within("purchased_at", start, end)
    if args.categories:
        category_values = ", ".join(map(quote, args.categories))
        period += f" AND category IN ({category_values})"
    grouping = f"{key}, category" if args.entity == "product" or args.per_category else key
    partition = "PARTITION BY category " if args.per_category else ""
    total = f"count(*) OVER ({partition.rstrip()})"
    order = "category, rank" if args.per_category else "rank"
    return f"""WITH item_lines AS (
        SELECT {key}, category, {total} AS category_units FROM category_sales WHERE {period}
    ), totals AS (
        SELECT {grouping}, count(*) AS units, max(category_units) AS category_units
        FROM item_lines JOIN {known_table} AS known USING ({key})
        GROUP BY {grouping}
    ), ranked AS (
        SELECT *, units / nullif(category_units, 0) AS share,
               row_number() OVER ({partition}ORDER BY units DESC, {key}) AS rank
        FROM totals
    )
    SELECT * FROM ranked WHERE rank <= {args.limit} ORDER BY {order}""", {
        "grain": f"{args.entity} and category" if args.per_category else args.entity,
        "units": dict(units="units", category_units="units", share="fraction"),
        "warnings": ["Counts delivered item lines. Shares use all matching category lines before ranking."],
    }


OPERATIONS = {
    "category_change": (CategoryChange, category_change,
        "Compare two periods by category. change=units_down (also reports distinct current sellers) "
        "or units_up_revenue_down (also reports average unit prices). Use the combined two adjacent months "
        "as start/end, or specify the current window and comparison_start/comparison_end inside parameters."),
    "category_seller_concentration": (CategoryConcentration, category_seller_concentration,
        "For each category find its leading seller whose share of that category's item revenue "
        "strictly exceeds minimum_share (fraction, default 0.5)."),
    "regional_category_rank": (RegionRank, regional_category_rank,
        "Top categories in one customer destination state by item revenue plus simultaneous platform-wide category ranks. Use state and limit."),
    "buyer_activity": (Parameters, buyer_activity,
        "Monthly active unique buyers and first-observed buyers based on cross-order buyer IDs and delivered orders."),
    "buyer_cohort": (BuyerCohort, buyer_cohort,
        "Count first delivered-purchase buyers in cohort_start/cohort_end and distinct members who bought again in start/end. "
        "cohort_end is exclusive like end: a January 2018 cohort is cohort_start=2018-01-01, cohort_end=2018-02-01."),
    "seller_growth": (SellerGrowth, seller_growth,
        "Whole calendar months. With seller_id, compare its monthly delivered revenue, orders and month-over-month deltas. "
        "Without seller_id select sellers with strictly increasing revenue every month and minimum_orders distinct orders per month."),
    "seller_concentration": (Ranking, seller_concentration,
        "Monthly share of platform item revenue for each month's independently selected top limit sellers; includes percentage-point change."),
    "seller_product_mix": (SellerProducts, seller_product_mix,
        "For seller_id, mode=top ranks products by revenue and reports their combined share of the seller total. "
        "mode=contribution lists positive product contributors and overall seller change between two periods. "
        "Use start/end for two adjacent months or comparison_start/comparison_end for the prior window."),
    "seller_destination_mix": (Seller, seller_destination_mix,
        "Distinct delivered order counts and shares by customer destination state for seller_id."),
    "seller_service": (SellerService, seller_service,
        "Calendar-day late and 1–2 star rating counts/rates with separate denominators. Supply seller_id and optional "
        "benchmark=true for a platform comparison. Or supply revenue_rank_limit for highest-revenue sellers above both platform rates. "
        "Specify attribution or platform_attribution only when requested; the default is single_seller for both."),
    "delivery_duration": (DeliveryDuration, delivery_duration,
        "Delivered purchase-to-actual-delivery duration by recipient state. Returns median and P90 in days plus eligible order count. "
        "duration=elapsed or calendar and percentile_method=continuous or discrete; defaults are disclosed."),
    "product_review_rate": (ProductReviewRate, product_review_rate,
        "Top products by low-rating rate among single-product delivered orders with at least minimum_reviews valid ratings. Use limit."),
    "late_order_details": (LateOrderDetails, late_order_details,
        "Top delivered orders to customer state at least minimum_days late in calendar days, with valid review scores when available."),
    "payment_breakdown": (Parameters, payment_breakdown,
        "Recorded BRL payments and distinct delivered orders per payment method. An order may use several methods."),
    "payment_installments": (PaymentInstallments, payment_installments,
        "Share of delivered orders using one payment method that have any record at least minimum_installments. Supply method."),
    "order_reconciliation": (Reconciliation, order_reconciliation,
        "Select a delivered order with at least two item lines and two payment records and return separate details and totals. "
        "Supply order_id only for explicit order selection."),
    "item_unit_rank": (ItemUnitRank, item_unit_rank,
        "Top products or sellers by delivered item-line quantity (not revenue). Supply entity=product or seller and limit; "
        "for top items per category set per_category=true; categories optionally filters named categories. Includes share of filtered units."),
}
