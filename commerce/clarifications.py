"""Localized explanations for recognized ambiguities and unavailable sources."""

import re
from typing import Literal


Reason = Literal[
    "ambiguous_period", "ambiguous_ranking_metric", "ambiguous_delivery_cutoff",
    "ambiguous_seller_attribution", "ambiguous_delivery_duration", "ambiguous_percentile",
    "view_conversion_unavailable", "refunds_unavailable", "margin_unavailable",
    "current_inventory_unavailable", "promotion_attribution_unavailable", "replenishment_inputs_unavailable",
    "causal_claim_unavailable", "unsupported_scope",
]

MESSAGES = {
    "ambiguous_period": ("请指定下单日期范围。", "What purchase date range should I use?"),
    "ambiguous_ranking_metric": ("请指定排行按已交付件数、商品成交额或其他指标计算。",
                                  "Should I rank by delivered units, item revenue, or another metric?"),
    "ambiguous_delivery_cutoff": ("请指定按最终交付状态回顾，还是只用当时已知送达的订单。",
                                   "Should I use final delivery status, or only orders known to have arrived by the planning cutoff?"),
    "ambiguous_seller_attribution": ("请指定服务统计是否仅用单卖家订单，以及平台分母是否采用同样口径。",
                                      "Should service metrics use single-seller orders or all participating orders, and should the platform use the same scope?"),
    "ambiguous_delivery_duration": ("请指定配送时长使用实际经过天数还是日期差。",
                                     "Should delivery time use elapsed days or the difference between calendar dates?"),
    "ambiguous_percentile": ("请指定 P90 用连续插值还是离散秩。",
                              "Should P90 use continuous interpolation or the discrete observed rank?"),
    "view_conversion_unavailable": ("浏览到支付转化率缺商品浏览事件及其与支付的归因。",
                                     "View-to-payment conversion needs product view events and a way to link them to payments."),
    "refunds_unavailable": ("退款率缺可归因的退款记录及计算分母。",
                             "Refund rates need attributable refund records and a defined denominator."),
    "margin_unavailable": ("净利润率缺商品成本、费用及净收入调整数据。",
                            "Net margin needs product costs, expenses, and adjustments to net revenue."),
    "current_inventory_unavailable": ("历史订单没有 SKU 级实时在库量，无法判断当前缺货。",
                                       "Historical orders do not contain current SKU-level stock, so they cannot identify current shortages."),
    "promotion_attribution_unavailable": (
        "估算优惠券增量需要券分配或曝光、关联的购买结果及可信对照组。",
        "Estimating coupon or promotion lift needs assignment or exposure, linked purchase outcomes, and a credible comparison group.",
    ),
    "replenishment_inputs_unavailable": (
        "补货量还需要在库、在途、预计需求和交期。已交付销量可以作为历史需求线索。",
        "A replenishment quantity also needs stock on hand, inbound stock, expected demand, and lead times. Delivered units provide historical demand evidence.",
    ),
    "causal_claim_unavailable": (
        "历史订单只能展示关联和分布，无法确定原因。可以改问两组的差异，或某项指标的构成。",
        "Historical orders can show associations and breakdowns, not causes. Ask for a comparison between groups or a breakdown of a metric instead.",
    ),
    "unsupported_scope": ("当前查询方法无法覆盖要求的全部指标和筛选。",
                           "The available query methods cannot cover all of the requested metrics and filters."),
}

_MISSING = (
    ("view_conversion_unavailable", r"浏览.{0,24}(转化|到支付)|view(?:s|ing)?.{0,30}(?:conversion|to.pay)|(?:conversion|funnel).{0,30}(?:views|visits|browse)"),
    ("refunds_unavailable", r"退款(?:率|金额|总额|笔数)|退货率|\b(?:refund rate|refund amount|refunded orders|how many refunds|total refunds|return rate)\b"),
    ("margin_unavailable", r"净利|利润率|\b(?:net profit|net margin|profit margin)\b"),
    ("current_inventory_unavailable", r"(?:现在|当前|实时).{0,16}(?:库存|缺货)|库存不足|目前缺货|\b(?:current stock|current inventory|on.hand stock|out of stock)\b"),
)
_PROMOTION = re.compile(r"\b(coupons?|vouchers?|discounts?|promotions?|subsid(?:y|ies))\b|优惠券|促销|补贴", re.I)
_ATTRIBUTION = re.compile(r"\b(caus\w*|incremental|uplift|lift|counterfactual|randomi[sz]ed|control group)\b|因果|增量|额外销量|带来.{0,8}(销量|成交)|对照组|随机分组", re.I)


# The wording check below decides this reason; the model is not offered the code,
# so it cannot use it to decline a breakdown such as "why did revenue change".
# A question that asks for a cause. Descriptive skills must not answer it as if
# their counts were an explanation.
_CAUSAL = re.compile(r"\bcaus(?:e[sd]?|ing|al|ation)\b|导致|因果", re.I)


def missing_data(question):
    reasons = [reason for reason, pattern in _MISSING if re.search(pattern, question, re.I)]
    if _PROMOTION.search(question) and _ATTRIBUTION.search(question):
        reasons.append("promotion_attribution_unavailable")
        if re.search(r"补货|replenish|reorder", question, re.I):
            reasons.append("replenishment_inputs_unavailable")
    elif _CAUSAL.search(question):
        reasons.append("causal_claim_unavailable")
    return reasons


def ambiguous_ranking(question, start, end):
    if not re.search(r"卖得最好|最畅销|best.sell(?:ing|er)|sold the best", question, re.I):
        return []
    if not re.search(r"商品|产品|SKU|product|item", question, re.I):
        return []
    reasons = []
    if not (start or end) and re.search(r"最近|近期|recent|lately", question, re.I) and not re.search(r"\d", question):
        reasons.append("ambiguous_period")
    if not re.search(r"件数|销量|成交额|订单数|unit|revenue|order count", question, re.I):
        reasons.append("ambiguous_ranking_metric")
    return reasons


def answer(reasons, en):
    return " ".join(MESSAGES[code][int(en)] for code in reasons)
