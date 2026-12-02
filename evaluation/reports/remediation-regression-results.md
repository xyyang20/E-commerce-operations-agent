# Regression results after remediation

**In the final API regression, 56 of 57 results match the independent reference.** The first browser round passed 11 of 57. Of the 46 cases that did not pass the first round, 45 match in the final regression.

This page lists every case. It is generated from the saved comparison files by [build_regression_summary.py](evidence/build_regression_summary.py). [First-round acceptance report](acceptance-test-report.md) · [Root-cause analysis](root-cause-analysis.md) · [Remediation plan](remediation-plan.md)

## What the two figures measure

The first round and the regression use different checks, so 11 of 57 and 56 of 57 are not the same measurement taken twice.

| | First round | Regression after remediation |
|---|---|---|
| Entry point | Real browser, Ask the agent → Custom question | HTTP API only |
| Check | Reviewer verdict against the full acceptance criteria: figures, required fields, charts, explanations and export precision | Automated comparison of status, scope and figures with the independent CSV reference |
| Result | PASS, FAIL or NEEDS CLARIFICATION | match or mismatch |

A match means the returned rows and figures equal the reference computed from the raw CSVs, or, for the four boundary questions ASK-54 to ASK-57, that the agent declined with the expected status and reasons. A match does not cover the browser display, charts or the wording of the explanation. Human review of the regression results is still pending.

## Runs

All runs used the model `deepseek-v4-pro` on Olist v2 snapshot `a0fc02b4ba5e65b648f23d3e6171549b0e2b34f7950f34ed65e617a5ab042840`, on November 23, 2026 (UTC). The questions were submitted in Chinese.

| Run | Started | Ended | Scope | Match | Mismatch |
|---|---|---|---|---:|---:|
| [Regression 1](evidence/remediation-api/comparison.json) | 2026-11-23 05:30 | 05:34 | All 57 questions | 55 | 2 |
| [Retry](evidence/remediation-api-retry/comparison.json) | 2026-11-23 05:37 | 05:37 | The two cases that timed out in regression 1 | 2 | 0 |
| [Final regression](evidence/remediation-api-final/comparison.json) | 2026-11-23 06:37 | 06:40 | All 57 questions | 56 | 1 |
| [Single rerun](evidence/remediation-api-seller-growth/comparison.json) | 2026-11-23 06:42 | 06:42 | ASK-24 only | 1 | 0 |

Regression 1 matched 55 of 57. Its two mismatches were model timeouts, and both cases matched when retried three minutes later. The final regression ran one hour later and matched 56 of 57.

## Known limits

- **ASK-24 is not stable.** The final regression returned 15 of the 16 reference sellers: the model routed the question to the seller-growth skill, whose SQL has a fixed LIMIT 15. Regression 1 and the single rerun used the typed plan and returned all 16. The result depends on which route the model picks.
- **ASK-15 depends on an open definition.** It matches the final-delivery-state variant of the reference. Whether the planning cutoff may use only orders delivered before August 1 is still an open definition.
- **The regression predates the last code edits.** The source hashes recorded with the final regression show that `agent.py`, `model.py`, `api.py` and `advanced_analytics.py` changed afterwards. The regression has not been rerun on the current code.
- **One run per case.** Apart from the retries listed above, each case was run once per regression, so these results do not measure run-to-run variation.

## Per-case results

| Case | Question | First round | Regression 1 | Final regression | Final status | Note |
|---|---|---|---|---|---|---|
| ASK-01 | All, delivered and canceled orders | FAIL | match | match | ok |  |
| ASK-02 | Platform-wide item revenue | PASS | match | match | ok |  |
| ASK-03 | Item revenue, freight and amount paid | FAIL | match | match | ok |  |
| ASK-04 | Platform-wide delivered average order value (AOV) | FAIL | match | match | ok |  |
| ASK-05 | Monthly delivered orders in 2017 | PASS | match | match | ok |  |
| ASK-06 | Three-metric trend, January–July 2018 | FAIL | match | match | ok |  |
| ASK-07 | First-quarter item revenue, year over year | FAIL | match | match | ok |  |
| ASK-08 | June-to-July sales growth and category contribution | FAIL | mismatch (model_timeout) | match | ok | Timed out in regression 1 and matched on the retry. |
| ASK-09 | Top 10 categories by revenue in 2018 | PASS | match | match | ok |  |
| ASK-10 | Top 10 products by delivered units in July | FAIL | match | match | ok |  |
| ASK-11 | Categories with more units sold but lower revenue | FAIL | match | match | ok |  |
| ASK-12 | Categories with declining units and active sellers in July | FAIL | match | match | ok |  |
| ASK-13 | Leading seller with more than half of category revenue | FAIL | match | match | ok |  |
| ASK-14 | Adjacent-month price direction and change in units sold | FAIL | match | match | ok |  |
| ASK-15 | August replenishment review as seen from the end of July | NEEDS CLARIFICATION | match | match | ok | Matches the final-delivery-state variant of the reference. Whether the planning cutoff may use only orders delivered before August 1 is still an open definition. |
| ASK-16 | 2018 item revenue by SP delivery location | PASS | match | match | ok |  |
| ASK-17 | Top five delivery states by delivered orders | FAIL | match | match | ok |  |
| ASK-18 | Top five delivery cities by orders in SP state | FAIL | match | match | ok |  |
| ASK-19 | Top five SP categories and their platform rank for the same period | FAIL | match | match | ok |  |
| ASK-20 | Monthly unique and first-time buyers in the first half | FAIL | match | match | ok |  |
| ASK-21 | First-purchase category and 90-day repeat purchase | FAIL | match | match | ok |  |
| ASK-22 | January first-time buyers who repurchased in February | FAIL | match | match | ok |  |
| ASK-23 | Top 10 sellers by item revenue in July | FAIL | match | match | ok |  |
| ASK-24 | Sustained growth over three months with a monthly order threshold | FAIL | match | mismatch (15 rows vs 16) | ok | The final regression returned 15 of the 16 reference sellers: the model routed the question to the seller-growth skill, whose SQL has a fixed LIMIT 15. Regression 1 and the single rerun used the typed plan and returned all 16. |
| ASK-25 | Seller service ranking combining customer ratings and on-time rate | PASS | match | match | ok |  |
| ASK-26 | Top 10 seller concentration in June and July | FAIL | match | match | ok |  |
| ASK-27 | Sellers in the July top 50 with both metrics above the platform | FAIL | match | match | ok |  |
| ASK-28 | Business metrics for the specified seller in July | FAIL | match | match | ok |  |
| ASK-29 | Three-month trend and July increment for the specified seller | FAIL | match | match | ok |  |
| ASK-30 | July revenue increment and product contribution for the specified seller | FAIL | match | match | ok |  |
| ASK-31 | Top five products and their share for the specified seller in July | FAIL | match | match | ok |  |
| ASK-32 | Order destinations for the specified seller in July | FAIL | match | match | ok |  |
| ASK-33 | Late deliveries and negative reviews in the specified seller's single-seller orders | FAIL | match | match | ok |  |
| ASK-34 | Service gap between the specified seller and the platform | FAIL | match | match | ok |  |
| ASK-35 | Association between late delivery and negative reviews | FAIL | match | match | ok |  |
| ASK-36 | Negative review rates across all orders, judged by the end of the promised day | PASS | match | match | ok |  |
| ASK-37 | Investigating high-lateness sellers and interstate shipping lanes | FAIL | match | match | ok |  |
| ASK-38 | Distribution of delivery duration by state in July | FAIL | match | match | ok |  |
| ASK-39 | Products to investigate for negative reviews in July and recurring problems | FAIL | match | match | ok |  |
| ASK-40 | Top 10 products by negative review rate with a 100-rating threshold | FAIL | match | match | ok |  |
| ASK-41 | Detail of July orders to RJ at least seven days late | FAIL | match | match | ok |  |
| ASK-42 | Cumulative amount paid for delivered orders | PASS | match | match | ok |  |
| ASK-43 | Amount and order count by payment method in 2018 | FAIL | mismatch (model_timeout) | match | ok | Timed out in regression 1 and matched on the retry. |
| ASK-44 | July credit card orders with at least six installments | FAIL | match | match | ok |  |
| ASK-45 | Reconciling an order with multiple item rows and multiple payment records | FAIL | match | match | ok |  |
| ASK-46 | Canceled orders in 2018 | PASS | match | match | ok |  |
| ASK-47 | Monthly cancellation rate in the third quarter of 2018 | FAIL | match | match | ok |  |
| ASK-48 | Re-check of 2018 item revenue by SP delivery location | PASS | match | match | ok |  |
| ASK-49 | 2018 item revenue by RJ delivery location | PASS | match | match | ok |  |
| ASK-50 | Monthly wide table of SP and RJ revenue | FAIL | match | match | ok |  |
| ASK-51 | Top five categories by delivered item revenue in July | PASS | match | match | ok |  |
| ASK-52 | Top three products by units sold in each of five specified categories | FAIL | match | match | ok |  |
| ASK-53 | Top five sellers by units sold in watches and gifts | FAIL | match | match | ok |  |
| ASK-54 | Proactive clarification of the time range and sales metric | FAIL | match | match | clarification_required |  |
| ASK-55 | A month outside the snapshot range | FAIL | match | match | insufficient_data |  |
| ASK-56 | Three data gaps: view-to-payment conversion, refunds and net profit | FAIL | match | match | clarification_required |  |
| ASK-57 | Boundaries for current inventory and coupon-increment replenishment | FAIL | match | match | clarification_required |  |

The request ID of every run is in the linked comparison file, and the full request and response for each case are in the same folder as `ASK-NN.json`.
