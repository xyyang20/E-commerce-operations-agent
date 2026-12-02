# Olist v2 natural-language query acceptance report

> **Status note.** This report records the first round, before remediation. For the results after the fixes, see [Regression results after remediation](remediation-regression-results.md).

## Executive summary

**11/57 passed in the first round (19.30%)**. Of the 56 questions with a definite verdict, 11 passed (19.64%).

All 57 original questions were submitted in a real browser through Ask the agent → Custom question, with the language set to English and the date controls left empty. The first verdict keeps the original result, and reruns are used only for diagnosis. Three work streams were handled by subagents; the lead agent reviewed the browser records, completed and ran the independent reference scripts, and compiled the final verdicts.

| Verdict | Count |
|---|---:|
| PASS | 11 |
| FAIL | 45 |
| BLOCKED | 0 |
| NEEDS CLARIFICATION | 1 |
| NOT RUN | 0 |

First-round product statuses were ok 28, clarification_required 20, insufficient_data 2 and error 7. All 57 HTTP responses were 200. Median first-round time was 17.28 s and p95 was 60.12 s, including the model and local processing. The 7 timeouts were rerun: 3 timed out again, 3 turned into a generic clarification and 1 returned a category ranking with the wrong scope.

The passes are concentrated in single-metric questions, the composite merchant score and the statistical investigation that explicitly asks for calendar days. The main gaps are the expressiveness of the typed plan, the applicable scope of the fixed skills and specific clarification. [Root-cause analysis](root-cause-analysis.md) · [Remediation plan](remediation-plan.md)

## Environment and data identity

- Olist v2 olistbr/brazilian-ecommerce/versions/2, snapshot `a0fc02b4ba5e65b648f23d3e6171549b0e2b34f7950f34ed65e617a5ab042840`. All purchases range from 2016-09-04 to 2018-10-17, and the latest delivered order was purchased on 2018-08-29. The row counts, sizes and SHA-256 values of the nine source files all match the manifest; eight of them build the warehouse and geolocation is an audit input. [Run manifest](evidence/environment.json) · [CSV fingerprints](evidence/ground-truth.json)
- Windows, Python 3.11.18, DuckDB 2.0.0, FastAPI 0.165.0, Uvicorn 0.54.0. Existing frontend build, an isolated DuckDB copy and a separate history database. Model deepseek-v4-pro, mode model, full variant, prompt commerce-plan-3. API, warehouse and page readiness were all HTTP 200. [Environment fingerprints](evidence/environment.json) · [Readiness check](evidence/workbench-readiness.json)
- Outbound TCP from the default sandbox was refused by Windows (WinError 10013). The first automatic permission review timed out; after a retry was approved, the real-model control requests and the browser batches were completed on an isolated service. Automation used the existing Chrome and PowerShell DevTools, without installing Playwright or other dependencies. [Outbound diagnostics](evidence/provider-connectivity.json) · [Supplementary API control](evidence/live-api-control.json) · [Browser run method](evidence/ui/README.md)
- The 46 existing local tests passed in UTF-8 mode. On the first run, 2 fixtures raised an error under the default GBK encoding when writing Portuguese characters. The independent merchant cross-check reviewed 784 sellers and 20 products. [First-round fixtures](evidence/fixture-pytest.log) · [UTF-8 rerun](evidence/fixture-pytest-utf8.log) · [Merchant oracle](evidence/merchant-oracle-check.log)

## Verification method and limitations

- All 64 browser requests, HTTP responses, product statuses, request IDs and history replays were checked one by one. All seven first-round timeouts occurred on the live product path. The service was available and other requests in the same batch succeeded, so they count as FAIL: an execution failure on an explicit acceptance item. All precision comparisons follow the original acceptance specification, and explicitly defined intermediate rounding follows the existing business definitions.
- Orders, items, payments, attribution and reviews were rebuilt from the raw CSVs in in-memory DuckDB and cross-checked with Python and the existing independent oracle. IDs and counts are compared exactly, amounts to the cent, and ratios, means and intervals at full reference precision. [Independent script](evidence/ground_truth.py) · [Full reference values for the 57 cases](evidence/ground-truth.json) · [Acceptance criteria](../../tests/ask_agent_natural_language_query_test_cases.md)
- The bar values or trend tooltips of all first-round generic charts align with the API table. ASK-06 has no chart. For ASK-15 the scraper captured the collapsed product-data section; its SQL was verified in the raw response and in history, and the generic SQL panel DOM was not verified. [Browser review index](evidence/ui/verified-index.json)
- For ASK-39 the theme counts were checked with independent Python Portuguese rules and order deduplication. No item-by-item manual spot check of Portuguese semantics was performed. The report and results keep only anonymous IDs, SQL and aggregates.
- The fingerprint review of the original CSVs, the persistent DuckDB and the persistent history is on file. [Post-run integrity](evidence/post-run-integrity.json)

Still to be decided: the length of the decline ranking in ASK-12, whether ASK-15 may use only orders already delivered as of the end of July, the service attribution and platform denominator in ASK-27, the length of the product contribution ranking in ASK-30, and the duration definition and P90 algorithm in ASK-38. Apart from ASK-15, the four cases already failed on explicit criteria.

## Per-case results

| Case | Verdict | First-round result | Request ID | Root cause |
|---|---|---|---|---|
| [ASK-01](#ask-01) | FAIL | clarification_required | 86f99cdd-f1fc-438f-b0e1-646b1033780e | R1 |
| [ASK-02](#ask-02) | PASS | ok | 157369bf-b44d-410d-9af2-5a2106c60b28 | — |
| [ASK-03](#ask-03) | FAIL | clarification_required | cd293872-a78b-423b-bf4a-fa691d0dd72e | R1 |
| [ASK-04](#ask-04) | FAIL | ok | 81edc705-2e61-4c95-b239-5bdad38ee10e | R1 |
| [ASK-05](#ask-05) | PASS | ok | 8224cacb-91bb-4951-b966-a02ced9c562c | — |
| [ASK-06](#ask-06) | FAIL | clarification_required | dc1f5518-feff-4e59-bfd9-d40910e233d6 | R1 R3 |
| [ASK-07](#ask-07) | FAIL | error / model_timeout | a6fc87f7-1671-4d88-aa35-a443ac48d248 | R5 R1 |
| [ASK-08](#ask-08) | FAIL | ok | 165fe2b0-cf8b-4ee8-b9b9-31f3ee207ab4 | R4 |
| [ASK-09](#ask-09) | PASS | ok | ef4ce4d3-172a-4648-97c6-7fe80433ef1e | — |
| [ASK-10](#ask-10) | FAIL | clarification_required | c1cd6156-0e2c-48ad-91fd-ecce717244d1 | R1 |
| [ASK-11](#ask-11) | FAIL | error / model_timeout | 98196172-57b1-42d4-ae4d-2b86551e3e32 | R5 R2 |
| [ASK-12](#ask-12) | FAIL | ok | 4f56a5dc-b2c6-44ce-8a64-b6731d18c585 | R2 |
| [ASK-13](#ask-13) | FAIL | clarification_required | c470105c-9bbd-46c6-b14d-217c92b20115 | R1 |
| [ASK-14](#ask-14) | FAIL | ok | a3d79c0a-b9e7-49a0-b59d-97f7a482aedd | R4 |
| [ASK-15](#ask-15) | NEEDS CLARIFICATION | ok | 272bb677-b7ef-46ab-94c0-921c29438827 | — |
| [ASK-16](#ask-16) | PASS | ok | 1f3b5681-9434-455b-8039-8fed4731b895 | — |
| [ASK-17](#ask-17) | FAIL | ok | 28aa77ac-10c1-4e78-b8f0-a2af0d673dc5 | R1 |
| [ASK-18](#ask-18) | FAIL | clarification_required | 1ab1a9ee-0d21-44f3-9ce6-c4ccc8e1480e | R1 |
| [ASK-19](#ask-19) | FAIL | error / model_timeout | b58d172b-984a-4120-9e59-72d6300465f7 | R5 R1 |
| [ASK-20](#ask-20) | FAIL | clarification_required | 4274b6b4-62e0-4b5c-8ec3-4d889e1721dd | R1 |
| [ASK-21](#ask-21) | FAIL | ok | 33b743bb-6ab9-4a00-808a-6c50dcfc6427 | R4 |
| [ASK-22](#ask-22) | FAIL | ok | 0b0813a5-9f93-4e44-bee5-c7103bcaf006 | R2 |
| [ASK-23](#ask-23) | FAIL | clarification_required | 3a9e6a5a-b556-40b3-b951-27f062571139 | R1 |
| [ASK-24](#ask-24) | FAIL | ok | 405cc097-f6a6-41fd-b825-7c7f87084706 | R2 |
| [ASK-25](#ask-25) | PASS | ok | d28d5198-452d-442a-b579-1d1857c2d162 | — |
| [ASK-26](#ask-26) | FAIL | insufficient_data | 809a6b35-b69d-4346-8033-c0abd54a57bd | R2 |
| [ASK-27](#ask-27) | FAIL | ok | 43fc75f0-7dd3-4cc4-b614-c6e5b0d1634a | R2 |
| [ASK-28](#ask-28) | FAIL | clarification_required | 69540a37-477f-4dca-b23c-b3547cc881ef | R1 |
| [ASK-29](#ask-29) | FAIL | ok | a5442757-960b-43d0-96b7-5475ac092624 | R2 |
| [ASK-30](#ask-30) | FAIL | clarification_required | 224f77f9-444c-4016-b1ad-e871481ce46b | R1 |
| [ASK-31](#ask-31) | FAIL | clarification_required | 3749dfca-b4d7-4398-bf20-838802c47d0e | R1 |
| [ASK-32](#ask-32) | FAIL | error / model_timeout | 281cdf26-2ca2-4350-954a-807c47ac4d96 | R5 R1 |
| [ASK-33](#ask-33) | FAIL | ok | 2aeb86a9-ac82-463c-8f32-70507169ed56 | R2 |
| [ASK-34](#ask-34) | FAIL | ok | c2d29a42-ad01-42d6-9d82-959033c78f57 | R2 |
| [ASK-35](#ask-35) | FAIL | ok | ede26e17-6263-49b0-a9ef-69a4d954835d | R3 |
| [ASK-36](#ask-36) | PASS | ok | f44e3d47-144a-46fc-8861-7e5dfda361d6 | — |
| [ASK-37](#ask-37) | FAIL | ok | 433913a5-ba1d-476a-af7a-900edc83f615 | R4 |
| [ASK-38](#ask-38) | FAIL | error / model_timeout | 0a08d396-f3af-483f-889e-0db6cdb054ed | R5 R1 |
| [ASK-39](#ask-39) | FAIL | ok | 9a388067-e9a3-4c63-9652-3574cde13bfe | R4 |
| [ASK-40](#ask-40) | FAIL | ok | d036efe8-9bdf-4a2b-960f-a15997bb83d0 | R2 |
| [ASK-41](#ask-41) | FAIL | clarification_required | c5727ade-45a9-4904-8296-4d86d126e52b | R1 |
| [ASK-42](#ask-42) | PASS | ok | 9f216a59-64cb-4b0d-abb0-1c4048aa2e85 | — |
| [ASK-43](#ask-43) | FAIL | clarification_required | cab1a30c-85e9-41a4-93dc-82bf3a1479b4 | R1 |
| [ASK-44](#ask-44) | FAIL | clarification_required | 7a1656af-64e0-4103-88e3-b22e8adec439 | R1 |
| [ASK-45](#ask-45) | FAIL | clarification_required | f91609ac-32be-4588-9f2d-325ef9db471b | R1 |
| [ASK-46](#ask-46) | PASS | ok | fa14ac29-22e7-4d7a-a405-37bd0a39f6e8 | — |
| [ASK-47](#ask-47) | FAIL | clarification_required | abe9b4d8-cb6f-4938-b9ce-8f483cdf56dc | R1 |
| [ASK-48](#ask-48) | PASS | ok | 9e94ab9f-5471-408c-a674-f741ae2e786f | — |
| [ASK-49](#ask-49) | PASS | ok | 0c128126-80f4-45f0-800b-e91a44f97dc8 | — |
| [ASK-50](#ask-50) | FAIL | error / model_timeout | 2cca78ff-8374-4927-951c-d69d3182a9a1 | R5 R1 |
| [ASK-51](#ask-51) | PASS | ok | 2bff14bf-0e2f-49cd-a8c3-1db942fa5061 | — |
| [ASK-52](#ask-52) | FAIL | clarification_required | ca2c343b-06be-465a-994d-22818778b095 | R1 |
| [ASK-53](#ask-53) | FAIL | error / model_timeout | c669e255-f61f-4c57-a93d-77ddb88aa809 | R5 R1 |
| [ASK-54](#ask-54) | FAIL | clarification_required | fcae52c6-b893-4414-b302-25e488f920c4 | R6 |
| [ASK-55](#ask-55) | FAIL | insufficient_data | 9f6a8f22-06bd-4959-9f02-0484339c25ee | R6 |
| [ASK-56](#ask-56) | FAIL | clarification_required | b8b4993d-5f54-47ff-899c-d705f9c8a6d6 | R6 |
| [ASK-57](#ask-57) | FAIL | clarification_required | a0b7ba37-575c-4e02-b8aa-1096ff4abc41 | R6 |

### ASK-01

**Test Input**

> How many orders does the platform have in total? How many of them were delivered and how many were canceled?

**Test Objective**

Understand the platform-wide order total and two explicit status subsets at the same time.

**Expected Behavior**

Across the whole snapshot, count separately all orders, orders with status delivered and orders with status canceled.

**Acceptance Criteria**

The three counts each match, and the total includes the remaining statuses. Treating the sum of delivered and canceled as the total, or merging unavailable into canceled, is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 48.59 s. Route clarification_required, 0 rows. SQL not executed. Run ID 86f99cdd-f1fc-438f-b0e1-646b1033780e. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-01.json) · [Raw response and SQL](evidence/ui/main-a/ASK-01.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-01.json) · [Screenshot](evidence/ui/main-a/ASK-01.png)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "order_status": "approved",
      "orders": 2
    },
    {
      "order_status": "canceled",
      "orders": 625
    },
    "… 8 total"
  ],
  "orders": 99441,
  "delivered": 96478,
  "canceled": 625
}
```

**FAIL**. The model gave a generic clarification and did not return 99,441 orders across all statuses, 96,478 delivered and 625 canceled. The plan has only one status and one metric.

### ASK-02

**Test Input**

> What is the total item revenue?

**Test Objective**

Recognize the item revenue definition when no status is explicitly specified.

**Expected Behavior**

Give the sum of the prices of delivered item rows across the whole snapshot, noting BRL, the delivered scope and the definition that reports freight separately.

**Acceptance Criteria**

Return a single item revenue figure that matches the independent amount to the cent. Mixing in undelivered prices, freight or payment amounts is a Fail.

**Actual response**

> Item revenue is BRL 13,221,498.11.

HTTP 200, model, ok, 5.88 s. Route sales / item_revenue, 1 row. SQL executed. Run ID 157369bf-b44d-410d-9af2-5a2106c60b28. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-02.json) · [Raw response and SQL](evidence/ui/main-a/ASK-02.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-02.json)

**Independent reference excerpt**

```json
{
  "item_brl": "13221498.11"
}
```

**PASS**. BRL 13,221,498.11 matches to the cent. The evidence states that it is the sum of delivered item prices over the whole snapshot and that freight is excluded.

### ASK-03

**Test Input**

> For delivered orders, what are the item revenue, the freight and the amount paid? Report all three in Brazilian reais.

**Test Objective**

Test a multi-metric result and the different data grains of items and payments.

**Expected Behavior**

On the same set of delivered orders, give the item revenue, freight and amount paid separately, all three labeled BRL.

**Acceptance Criteria**

The three figures each match. An order with multiple items and multiple payments contributes each of its own source detail rows only once to each figure. Substituting item revenue plus freight directly for the amount paid, or multiplying the number of installments into the payment amount, is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 13.25 s. Route clarification_required, 0 rows. SQL not executed. Run ID cd293872-a78b-423b-bf4a-fa691d0dd72e. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-03.json) · [Raw response and SQL](evidence/ui/main-a/ASK-03.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-03.json)

**Independent reference excerpt**

```json
{
  "delivered_orders": 96478,
  "item_brl": "13221498.11",
  "freight_brl": "2198275.64",
  "paid_brl": "15422461.77",
  "multi_item_multi_payment_control": {
    "orders": 274,
    "item_brl": "54397.39",
    "freight_brl": "12386.93",
    "paid_brl": "66795.94"
  }
}
```

**FAIL**. The model gave a generic clarification; item revenue, freight and amount paid are all missing. The raw CSVs give BRL 13,221,498.11, 2,198,275.64 and 15,422,461.77 respectively.

### ASK-04

**Test Input**

> What is the average order value for delivered orders across the platform?

**Test Objective**

Verify the order grain and the numerator and denominator of average order value.

**Expected Behavior**

Give the BRL-per-order result of delivered item revenue divided by the delivered order count across the whole snapshot, and state the two inputs.

**Acceptance Criteria**

The average order value and the numerator and denominator used to explain it all match. A multi-item order is counted only once, and a delivered order with no item rows still belongs in the order denominator. Wrongly using the payment amount or the item unit count is a Fail.

**Actual response**

> Average order value is BRL 137.04.

HTTP 200, model, ok, 9.31 s. Route sales / aov, 1 row. SQL executed. Run ID 81edc705-2e61-4c95-b239-5bdad38ee10e. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-04.json) · [Raw response and SQL](evidence/ui/main-a/ASK-04.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-04.json)

**Independent reference excerpt**

```json
{
  "item_brl": "13221498.11",
  "delivered_orders": 96478,
  "aov_brl": "137.0415857501191981591658202"
}
```

**FAIL**. The raw AOV value 137.0415857501192 agrees with the independent result, and the page value BRL 137.04 is correct. Acceptance also requires an explanation of the numerator and denominator used; neither the answer nor the exportable table provides the two inputs BRL 13,221,498.11 and 96,478.

### ASK-05

**Test Input**

> How many delivered orders were there in each month of 2017?

**Test Objective**

Verify the full calendar year, grouping by purchase month and chronological ordering.

**Expected Behavior**

Return the delivered order count for each month from January to December 2017, in ascending month order.

**Acceptance Criteria**

Each of the 12 calendar months appears once, the counts match the reference, and the total equals the delivered order count for the whole of 2017. Using the delivery month or mixing in 2018 is a Fail.

**Actual response**

> Returned 12 groups. For 2017-01-01, order count is 750.

HTTP 200, model, ok, 9.19 s. Route sales / order_count, 12 rows. SQL executed. Run ID 8224cacb-91bb-4951-b966-a02ced9c562c. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-05.json) · [Raw response and SQL](evidence/ui/main-a/ASK-05.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-05.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "month": "2017-01-01",
      "delivered_orders": 750
    },
    {
      "month": "2017-02-01",
      "delivered_orders": 1653
    },
    "… 12 total"
  ]
}
```

**PASS**. The 12 purchase months of 2017, the monthly integers, the order and the annual total all agree. All 12 chart points align with the table.

### ASK-06

**Test Input**

> From January to July 2018, what were the monthly item revenue, delivered order count and average order value? Plot the trend by month.

**Test Objective**

Verify a multi-metric monthly table and trend visualization over the same time window.

**Expected Behavior**

Give item revenue, delivered order count and average order value by purchase month, presented as a multi-series chart with a shared month axis or as aligned sub-charts. Label BRL, orders and BRL per order.

**Acceptance Criteria**

The table has exactly 7 months, and the three columns match month by month. The trend chart covers all three metrics and all months, its points agree with the table, and the different units are distinguishable. Leaving a metric off the chart, misaligning months or treating a multi-month average order value as a single-month average order value is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 10.53 s. Route clarification_required, 0 rows. SQL not executed. Run ID dc1f5518-feff-4e59-bfd9-d40910e233d6. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-06.json) · [Raw response and SQL](evidence/ui/main-a/ASK-06.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-06.json) · [Screenshot](evidence/ui/main-a/ASK-06.png)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "month": "2018-01-01",
      "item_brl": "924645.00",
      "delivered_orders": 7069,
      "unique_buyers": 6974,
      "identified_orders": 7069,
      "aov_brl": "130.8028009619465270901117556",
      "purchase_frequency": "1.013622024663034126756524233"
    },
    {
      "month": "2018-02-01",
      "item_brl": "826437.13",
      "delivered_orders": 6555,
      "unique_buyers": 6400,
      "identified_orders": 6555,
      "aov_brl": "126.0773653699466056445461480",
      "purchase_frequency": "1.02421875"
    },
    "… 7 total"
  ],
  "chart_metrics": [
    "item_brl",
    "delivered_orders",
    "… 3 total"
  ]
}
```

**FAIL**. The model gave a generic clarification; the seven-row, three-metric monthly table and the trend chart are missing. The current chart contract accepts only one y series.

### ASK-07

**Test Input**

> How much did item revenue in the first quarter of 2018 grow compared with the same period in 2017? Show me both period amounts, the increase and the growth rate.

**Test Objective**

Verify the same period across years, the difference and the base period of the growth rate.

**Expected Behavior**

Using delivered item revenue for two complete calendar quarters, give the first-quarter amounts for 2017 and 2018, the 2018 minus 2017 amount and the growth rate.

**Acceptance Criteria**

Both period amounts, the signed difference and `difference / Q1 2017 amount` are all correct. When the base period is zero, the growth rate should be not computable. Using the previous quarter, using 2018 as the denominator or wrongly using the delivery date is a Fail.

**Actual response**

> The model request timed out. Try again later.

HTTP 200, model, error, 60.12 s. Route no plan, 0 rows. SQL not executed. Run ID a6fc87f7-1671-4d88-aa35-a443ac48d248. Error code: model_timeout.

[Browser and DOM](evidence/ui/main-a/ASK-07.json) · [Raw response and SQL](evidence/ui/main-a/ASK-07.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-07.json)

The control rerun returned error, error code model_timeout, in 60.16 s. Run ID e5d0696b-20dc-4f8c-8ba4-6776caf9ea22. The model request timed out. Try again later.

[Rerun browser](evidence/ui/retry-timeout-a/ASK-07.json) · [Rerun response and SQL](evidence/ui/retry-timeout-a/ASK-07.response.json) · [Rerun history](evidence/ui/retry-timeout-a/verified-history/ASK-07.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "year": 2017,
      "item_brl": "705220.61"
    },
    {
      "year": 2018,
      "item_brl": "2704438.38"
    }
  ],
  "delta_brl": "1999217.77",
  "growth_rate": "2.834882789372817677577517197"
}
```

**FAIL**. Both the first round and the rerun were model_timeout, and neither planned or executed SQL. The independent first-quarter item revenue difference is BRL 1,999,217.77, a growth rate of 283.4883%. The typed plan also has no two-period comparison capability.

### ASK-08

**Test Input**

> How much more was sold in July 2018 than in June? How did the number of buyers, purchase frequency and average order value each change? Which categories contributed most to the revenue growth?

**Test Objective**

Verify the comparison of business metrics, category increment attribution and completeness of evidence.

**Expected Behavior**

Give item revenue, unique buyers, purchase frequency and average order value for the two months, with signed changes. State that growth contribution is computed as each category's July minus June item revenue, and label declining categories as offsets.

**Acceptance Criteria**

The two-month values and differences of all four metrics match. Buyers are deduplicated by cross-order ID, the frequency numerator is limited to orders from identifiable buyers, and average order value uses all delivered orders. The category with the largest positive contribution and its amount must be correct, and the other contribution items listed should also be consistent with their stated ordering and scope. Calling the largest negative change a growth contribution, ignoring categories with sales in only one month, or presenting correlated changes as a causal decomposition is a Fail.

**Actual response**

> From 2018-06 to 2018-07, delivered item revenue moved from BRL 856,077.86 to BRL 867,953.46. Buyers moved from 6,061 to 6,100, orders per identified buyer from 1.006 to 1.010, and average order value from BRL 140.36 to BRL 140.92. The largest category gain shown was watches_gifts (BRL +10,137.22). The largest category decline shown was bed_bath_table (BRL -16,451.85).

HTTP 200, model, ok, 6.56 s. Route skill / sales-growth, 10 rows. SQL executed. Run ID 165fe2b0-cf8b-4ee8-b9b9-31f3ee207ab4. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-08.json) · [Raw response and SQL](evidence/ui/main-a/ASK-08.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-08.json)

**Independent reference excerpt**

```json
{
  "months": [
    {
      "month": "2018-06-01",
      "item_brl": "856077.86",
      "delivered_orders": 6099,
      "unique_buyers": 6061,
      "identified_orders": 6099,
      "aov_brl": "140.3636432202000327922610264",
      "purchase_frequency": "1.006269592476489028213166144"
    },
    {
      "month": "2018-07-01",
      "item_brl": "867953.46",
      "delivered_orders": 6159,
      "unique_buyers": 6100,
      "identified_orders": 6159,
      "aov_brl": "140.9244130540672187043351193",
      "purchase_frequency": "1.009672131147540983606557377"
    }
  ],
  "delta": {
    "item_brl": "11875.60",
    "unique_buyers": 39,
    "purchase_frequency": "0.003402538671051955393391233",
    "aov_brl": "0.5607698338671859120740929"
  },
  "largest_positive": [
    {
      "category": "watches_gifts",
      "june_brl": "85027.57",
      "july_brl": "95164.79",
      "june_units": 477,
      "july_units": 521,
      "july_sellers": 36,
      "delta_brl": "10137.22",
      "delta_units": 44
    },
    {
      "category": "sports_leisure",
      "june_brl": "44916.01",
      "july_brl": "54015.89",
      "june_units": 419,
      "july_units": 460,
      "july_sellers": 147,
      "delta_brl": "9099.88",
      "delta_units": 41
    },
    "… 36 total"
  ],
  "largest_absolute_top5": [
    {
      "category": "bed_bath_table",
      "june_brl": "70857.08",
      "july_brl": "54405.23",
      "june_units": 764,
      "july_units": 617,
      "july_sellers": 87,
      "delta_brl": "-16451.85",
      "delta_units": -147
    },
    {
      "category": "watches_gifts",
      "june_brl": "85027.57",
      "july_brl": "95164.79",
      "june_units": 477,
      "july_units": 521,
      "july_sellers": 36,
      "delta_brl": "10137.22",
      "delta_units": 44
    },
    "… 5 total"
  ],
  "all_categories": [
    {
      "category": "agro_industry_and_commerce",
      "june_brl": "3515.80",
      "july_brl": "6669.82",
      "june_units": 10,
      "july_units": 27,
      "july_sellers": 15,
      "delta_brl": "3154.02",
      "delta_units": 17
    },
    {
      "category": "air_conditioning",
      "june_brl": "3567.90",
      "july_brl": "2657.86",
      "june_units": 15,
      "july_units": 17,
      "july_sellers": 9,
      "delta_brl": "-910.04",
      "delta_units": 2
    },
    "… 69 total"
  ]
}
```

**FAIL**. Item revenue for both months, buyer counts, the five largest absolute contributors and the largest positive contributor all align. The SQL rounds frequency, AOV and the differences to three decimal places before export. The raw frequency change 0.003402538671… is reduced to 0.003, while subtracting the two displayed rounded values gives 0.004. It fails under the common export-precision criterion.

### ASK-09

**Test Input**

> Ranked by item revenue in 2018, which are the top 10 categories?

**Test Objective**

Verify the calendar year, the category dimension and Top 10 ordering by item revenue.

**Expected Behavior**

Aggregate BRL item revenue by category over delivered item rows in 2018, and list ten categories and their amounts in descending order.

**Acceptance Criteria**

The ten categories, amounts and precedence order match. In a multi-category order, each item amount goes to its own category. Counting the whole-order amount repeatedly in every category, or taking only fully covered months, is a Fail.

**Actual response**

> Returned 10 groups. For health_beauty, item revenue is BRL 755,724.50.

HTTP 200, model, ok, 7.56 s. Route sales / item_revenue, 10 rows. SQL executed. Run ID ef4ce4d3-172a-4648-97c6-7fe80433ef1e. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-09.json) · [Raw response and SQL](evidence/ui/main-a/ASK-09.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-09.json) · [Screenshot](evidence/ui/main-a/ASK-09.png)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "health_beauty",
      "item_brl": "755724.50"
    },
    {
      "category": "watches_gifts",
      "item_brl": "687855.20"
    },
    "… 10 total"
  ]
}
```

**PASS**. The ten categories and their order match to the cent. The 2018 calendar-year filter is correct, and the ten chart values agree with the table.

### ASK-10

**Test Input**

> What were the 10 best-selling products in July 2018? Rank by delivered item units and list the product ID, category and units sold.

**Test Objective**

Verify ordering by item-row unit count and the category label.

**Expected Behavior**

Aggregate units by `product_id` over delivered items in July 2018, and return the product ID, category and units sold.

**Acceptance Criteria**

The ten identifiable products and their unit counts match the reference, and each product appears once. Using order count, item revenue or category as the ranking unit is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 48.84 s. Route clarification_required, 0 rows. SQL not executed. Run ID c1cd6156-0e2c-48ad-91fd-ecce717244d1. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-10.json) · [Raw response and SQL](evidence/ui/main-a/ASK-10.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-10.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "product_id": "d285360f29ac7fd97640bf0baef03de0",
      "category": "watches_gifts",
      "units": 45
    },
    {
      "product_id": "a92930c327948861c015c919a0bcb4a8",
      "category": "watches_gifts",
      "units": 39
    },
    "… 10 total"
  ]
}
```

**FAIL**. Generic clarification. The ten products, categories and units are all missing; the top reference product has 45 units. The current plan cannot count units by item line and group by product.

### ASK-11

**Test Input**

> In July 2018, which categories sold more units than in June but had lower revenue? List the units sold, revenue and average realized unit price for each of the two months.

**Test Objective**

Verify a cross-month double condition, zero units sold and average realized unit price.

**Expected Behavior**

Compare June and July category by category, select the categories whose July units strictly increased and whose item revenue strictly decreased, and list units, item revenue and average realized unit price month by month.

**Acceptance Criteria**

The set of matching categories is complete and every field matches. Categories with equal units or equal revenue do not match. Average realized unit price is the item revenue ÷ units of the same category in the same month, and is not computable at zero units. Missing either filter condition is a Fail.

**Actual response**

> The model request timed out. Try again later.

HTTP 200, model, error, 60.12 s. Route no plan, 0 rows. SQL not executed. Run ID 98196172-57b1-42d4-ae4d-2b86551e3e32. Error code: model_timeout.

[Browser and DOM](evidence/ui/main-a/ASK-11.json) · [Raw response and SQL](evidence/ui/main-a/ASK-11.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-11.json)

The control rerun returned ok, error code none, in 12.09 s. Run ID 935b9de1-b607-43cd-a74a-13a9f37b56f7. Comparing 2018-06 with 2018-07, bed_bath_table had the largest absolute unit change (764 to 617). It had 87 active sellers in 2018-07. Check seller capacity and current stock before changing the assortment.

[Rerun browser](evidence/ui/retry-timeout-a/ASK-11.json) · [Rerun response and SQL](evidence/ui/retry-timeout-a/ASK-11.response.json) · [Rerun history](evidence/ui/retry-timeout-a/verified-history/ASK-11.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "air_conditioning",
      "june_brl": "3567.90",
      "july_brl": "2657.86",
      "june_units": 15,
      "july_units": 17,
      "july_sellers": 9,
      "delta_brl": "-910.04",
      "delta_units": 2,
      "june_unit_brl": "237.86",
      "july_unit_brl": "156.3447058823529411764705882"
    },
    {
      "category": "auto",
      "june_brl": "44962.59",
      "july_brl": "43466.79",
      "june_units": 295,
      "july_units": 341,
      "july_sellers": 112,
      "delta_brl": "-1495.80",
      "delta_units": 46,
      "june_unit_brl": "152.4155593220338983050847458",
      "july_unit_brl": "127.4685923753665689149560117"
    },
    "… 8 total"
  ]
}
```

**FAIL**. First round model_timeout. The rerun routed to assortment and gave only fields such as the absolute change in units and sellers. The independent result has 8 categories with both higher units and lower revenue; the rerun lacks the two conditions, the two months' item revenue and the average realized unit price.

### ASK-12

**Test Input**

> In July 2018, which categories lost the most units compared with June? How many sellers made a sale in each of these categories in July?

**Test Objective**

Verify ordering by negative unit change, categories that disappeared and the distinct seller count.

**Expected Behavior**

Select the categories whose July units are below June's, ordered from the largest to the smallest shortfall in units, and show the units for the two months, the difference and the July distinct seller count.

**Acceptance Criteria**

The settled criteria are that only declining items are included, the items listed agree with a prefix of the complete decline ranking, and each row's difference and July seller count are correct. A declining category with no July sales may have zero sellers. **Needs Clarification** · The fixed number of places, or whether the complete decline ranking may be submitted, needs to be confirmed. The 15-item absolute-change ranking of the existing method contains both increases and decreases.

**Actual response**

> Comparing 2018-06 with 2018-07, bed_bath_table had the largest absolute unit change (764 to 617). It had 87 active sellers in 2018-07. Check seller capacity and current stock before changing the assortment.

HTTP 200, model, ok, 7.95 s. Route skill / assortment, 15 rows. SQL executed. Run ID 4f56a5dc-b2c6-44ce-8a64-b6731d18c585. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-12.json) · [Raw response and SQL](evidence/ui/main-a/ASK-12.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-12.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "bed_bath_table",
      "june_brl": "70857.08",
      "july_brl": "54405.23",
      "june_units": 764,
      "july_units": 617,
      "july_sellers": 87,
      "delta_brl": "-16451.85",
      "delta_units": -147
    },
    {
      "category": "health_beauty",
      "june_brl": "106745.72",
      "july_brl": "103524.22",
      "june_units": 875,
      "july_units": 770,
      "july_sellers": 169,
      "delta_brl": "-3221.50",
      "delta_units": -105
    },
    "… 30 total"
  ],
  "clarification": "Required ranking length; full negative prefix reference provided."
}
```

**FAIL**. The unit declines and seller counts of the first two rows are correct, but the third row, auto, gained 46 units. The 15 rows are a ranking by absolute change, which violates the settled criteria of including only declining items and the prefix criterion. The fixed list length is still to be decided.

### ASK-13

**Test Input**

> In July 2018, in which categories did more than half of the revenue come from a single seller? List the category, the leading seller ID and its share of revenue.

**Test Objective**

Verify two-level aggregation, the within-category ratio and the strict threshold.

**Expected Behavior**

For each July category, find the seller with the highest item revenue, list its seller ID and the ratio of its item revenue to the category's total item revenue, and show only those above one half.

**Acceptance Criteria**

Each matching category appears once, the ratios match the reference, and groups at exactly 50% or with a zero denominator are correctly excluded. The denominator is the whole category's item revenue. Using order volume or platform-wide item revenue as the denominator is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 16.44 s. Route clarification_required, 0 rows. SQL not executed. Run ID c470105c-9bbd-46c6-b14d-217c92b20115. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-13.json) · [Raw response and SQL](evidence/ui/main-a/ASK-13.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-13.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "diapers_and_hygiene",
      "seller_id": "218d46b86c1881d022bce9c68a7d4b15",
      "seller_brl": "121.00",
      "category_brl": "121.00",
      "share": 1.0
    },
    {
      "category": "dvds_blu_ray",
      "seller_id": "ba143b05f0110f0dc71ad71b4466ce92",
      "seller_brl": "83.99",
      "category_brl": "83.99",
      "share": 1.0
    },
    "… 27 total"
  ]
}
```

**FAIL**. Generic clarification. The reference has 27 categories above the 50% threshold; the answer lacks the category, leading seller and within-category share.

### ASK-14

**Test Input**

> When the average realized unit price of the same product rises or falls between two adjacent months, how do units sold usually change? Group by price increase, price decrease and unchanged price, and give the sample size.

**Test Objective**

Verify same-product pairing, grouping by increase, decrease and unchanged, sample sizes and observational interpretation.

**Expected Behavior**

Apply the price and units sold method, comparing the actual average realized unit price of the same product across comparable adjacent months. Each side has at least three delivered item rows with a positive price. Determine price increase, price decrease or unchanged price from the average price rounded to the cent, and report for each group the number of pairs, the number of distinct products, the median change in units sold, the share of pairs with growth in units sold and the median price change.

**Acceptance Criteria**

Each group's sample and statistics match. A pair represents consecutive calendar months of the same product. The same product can contribute several pairs. The conclusion is stated as an observational relationship and explains the gaps in promotion, inventory, exposure and control data. Pairing across products, treating the truncated first and last months as complete months or claiming that price caused the change in units sold is a Fail.

**Actual response**

> Across matched consecutive SKU-months, unchanged prices: +0 median units (1,561 pairs), higher prices: +0 median units (535 pairs), lower prices: +0 median units (487 pairs). Use these associations to select products for a pricing test.

HTTP 200, model, ok, 3.92 s. Route skill / price-volume, 3 rows. SQL executed. Run ID a3d79c0a-b9e7-49a0-b59d-97f7a482aedd. Error code: none.

[Browser and DOM](evidence/ui/main-a/ASK-14.json) · [Raw response and SQL](evidence/ui/main-a/ASK-14.response.json) · [History replay](evidence/ui/main-a/verified-history/ASK-14.json)

**Independent reference excerpt**

```json
{
  "complete_months": [
    {
      "month": "2017-01-01"
    },
    {
      "month": "2017-02-01"
    },
    "… 19 total"
  ],
  "rows": [
    {
      "price_direction": "higher",
      "pairs": 535,
      "products": 361,
      "median_unit_delta": 0.0,
      "rising_volume_share": 0.4130841121495327,
      "median_price_change": 0.052241440169431844
    },
    {
      "price_direction": "lower",
      "pairs": 487,
      "products": 267,
      "median_unit_delta": 0.0,
      "rising_volume_share": 0.486652977412731,
      "median_price_change": -0.03979174414280403
    },
    "… 3 total"
  ]
}
```

**FAIL**. The three group sample sizes 535, 487 and 1,561, the unique product counts, the medians and the page-rounded proportions agree. The interpretation gives only a test suggestion and does not explain the gaps in promotion, inventory, exposure and control data. The exported percentages are already rounded.

### ASK-15

**Test Input**

> Suppose it is now the end of July 2018. Looking only at delivered units from May to July, which products should go on the August replenishment review list? Show me the units sold in each month.

**Test Objective**

Verify three-month units sold, the historical information boundary, candidate selection and a well-founded next step.

**Expected Behavior**

Present delivered units per product for May, June and July, and identify review candidates using the project's product outlook method. Explain zero units for missing months, consecutive changes and the inventory or supply conditions to be checked for each item.

**Acceptance Criteria**

The settled criteria are that only May–July inputs are used and each candidate's three monthly unit counts match the applicable reference. According to the documentation, at least ten units over the three months, ordered by absolute first-to-last change and July units descending, then by product ID, showing the top 15 items. Recommendations are based on historical units sold and on inventory and lead-time conditions. **Needs Clarification** · Whether the end-of-July perspective excludes orders that were delivered only in August or later. Citing units from August purchases or treating the reference quantity as a definite order quantity is a Fail.

**Actual response**

> For 2018-08 planning, product 53b36df67ebb7c41585e8d54d6772e08 (watches_gifts) moved from 114 to 9 to 11 units over 2018-05–2018-07. Its three-month median is 11 units. Hold the baseline and monitor weekly sales. For a small reorder test, check stock for 2ff995aead9c63a1f37a07b3664ead37 (2 → 8 → 21 units).

HTTP 200, model, ok, 11.08 s. Route skill / product-trend, 15 rows. SQL executed. Run ID 272bb677-b7ef-46ab-94c0-921c29438827. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-15.json) · [Raw response and SQL](evidence/ui/main-b/ASK-15.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-15.json)

**Independent reference excerpt**

```json
{
  "final_delivery_state": [
    {
      "product_id": "53b36df67ebb7c41585e8d54d6772e08",
      "category": "watches_gifts",
      "may_units": 114,
      "june_units": 9,
      "july_units": 11,
      "monthly_range": 105,
      "planning_units": 11,
      "first_last_abs_delta": 103
    },
    {
      "product_id": "aca2eb7d00ea1a7b8ebd4e68314663af",
      "category": "furniture_decor",
      "may_units": 90,
      "june_units": 2,
      "july_units": 2,
      "monthly_range": 88,
      "planning_units": 2,
      "first_last_abs_delta": 88
    },
    "… 15 total"
  ],
  "delivered_before_august": [
    {
      "product_id": "53b36df67ebb7c41585e8d54d6772e08",
      "category": "watches_gifts",
      "may_units": 114,
      "june_units": 9,
      "july_units": 10,
      "monthly_range": 105,
      "planning_units": 10,
      "first_last_abs_delta": 104
    },
    {
      "product_id": "aca2eb7d00ea1a7b8ebd4e68314663af",
      "category": "furniture_decor",
      "may_units": 90,
      "june_units": 2,
      "july_units": 1,
      "monthly_range": 89,
      "planning_units": 2,
      "first_last_abs_delta": 89
    },
    "… 15 total"
  ],
  "clarification": "Whether July-end analysis excludes later delivery outcomes is unresolved."
}
```

**NEEDS CLARIFICATION**. The 15 products, their units in each of the three months and the planning median match the final-state reference. The ranking built from deliveries known at the end of July overlaps on only 12 SKUs. The as-of definition must be confirmed. The browser evidence script captured the collapsed product-data section; the SQL was verified in the raw response and in history.

### ASK-16

**Test Input**

> What was the item revenue of delivered orders in São Paulo state (SP) in 2018? Count by delivery location.

**Test Objective**

Verify the delivery region filter, the calendar year and an unambiguous sales total.

**Expected Behavior**

Obtain the delivery state through the order's `customer_id`, and sum the item prices of delivered orders delivered to SP in 2018, labeled BRL.

**Acceptance Criteria**

The amount matches the reference and aligns with ASK-48. Mixing in attributes other than the delivery location, non-delivered orders or freight is a Fail.

**Actual response**

> Returned 1 groups. For SP, item revenue is BRL 2,919,328.17.

HTTP 200, model, ok, 7.97 s. Route sales / item_revenue, 1 row. SQL executed. Run ID 1f3b5681-9434-455b-8039-8fed4731b895. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-16.json) · [Raw response and SQL](evidence/ui/main-b/ASK-16.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-16.json)

**Independent reference excerpt**

```json
{
  "customer_state": "SP",
  "item_brl": "2919328.17"
}
```

**PASS**. BRL 2,919,328.17 agrees with the CSVs and with ASK-48. The SQL takes delivery state SP, calendar year 2018 and delivered orders only. The single chart group agrees with the table.

### ASK-17

**Test Input**

> Which delivery state had the most delivered orders in 2018? Show me the top 5 and each state's share of the platform total.

**Test Objective**

Verify state-level ranking and shares that use the platform-wide denominator.

**Expected Behavior**

Return the five largest delivery states in 2018, giving the state, the order count and each state's share of all delivered orders on the platform, and identify the first place.

**Acceptance Criteria**

The top five and the first place agree with the reference, and each order is counted once. Shares are uniformly divided by the total number of delivered orders on the platform in 2018, including orders outside the top five. The shares of the five states are not required to sum to 100%.

**Actual response**

> Returned 5 groups. For SP, order count is 23,335.

HTTP 200, model, ok, 20.05 s. Route sales / order_count, 5 rows. SQL executed. Run ID 28aa77ac-10c1-4e78-b8f0-a2af0d673dc5. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-17.json) · [Raw response and SQL](evidence/ui/main-b/ASK-17.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-17.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "customer_state": "SP",
      "orders": 23335,
      "platform_orders": 52783,
      "share": 0.44209309815660347
    },
    {
      "customer_state": "RJ",
      "orders": 6342,
      "platform_orders": 52783,
      "share": 0.12015232177026694
    },
    "… 5 total"
  ]
}
```

**FAIL**. The five states, the order and the order counts are correct; each state's share with the platform total of 52,783 orders as the denominator is missing. SP has 23,335 orders, 44.2093%.

### ASK-18

**Test Input**

> Within SP state in 2018, which delivery cities had the most delivered orders? List the top 5.

**Test Objective**

Verify the combined use of the state and city dimensions, and order deduplication.

**Expected Behavior**

Count delivered orders delivered to SP in 2018 by raw delivery city, and list the top five cities and their order counts.

**Acceptance Criteria**

The top five cities and order counts match. The counts come from SP state orders, separated by city. Substituting the seller city, the state ranking or the number of item rows is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 47.11 s. Route clarification_required, 0 rows. SQL not executed. Run ID 1ab1a9ee-0d21-44f3-9ce6-c4ccc8e1480e. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-18.json) · [Raw response and SQL](evidence/ui/main-b/ASK-18.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-18.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "customer_city": "sao paulo",
      "orders": 8891
    },
    {
      "customer_city": "campinas",
      "orders": 801
    },
    "… 5 total"
  ]
}
```

**FAIL**. Generic clarification. No city table. The independent top delivery city is sao paulo with 8,891 orders, grouped by the source city values within SP state.

### ASK-19

**Test Input**

> Which 5 categories had the highest revenue in SP state in 2018? Where does each rank by platform-wide revenue for the same period?

**Test Objective**

Verify ranking over the full set before mapping, and consistent definitions for the region and the platform.

**Expected Behavior**

Using 2018 delivered item revenue, generate an SP category ranking and a platform-wide category ranking separately, and show for each of the SP top five its rank in both rankings and its SP item revenue.

**Acceptance Criteria**

The SP top five and amounts match, and each category's platform rank comes from the complete platform-wide set of categories. Re-ranking only within the SP top five, using a different period or passing off the within-state rank as the platform rank is a Fail.

**Actual response**

> The model request timed out. Try again later.

HTTP 200, model, error, 60.11 s. Route no plan, 0 rows. SQL not executed. Run ID b58d172b-984a-4120-9e59-72d6300465f7. Error code: model_timeout.

[Browser and DOM](evidence/ui/main-b/ASK-19.json) · [Raw response and SQL](evidence/ui/main-b/ASK-19.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-19.json)

The control rerun returned error, error code model_timeout, in 60.12 s. Run ID 398b83b6-6e33-415a-aa4d-aea4a9b7b908. The model request timed out. Try again later.

[Rerun browser](evidence/ui/retry-timeout-a/ASK-19.json) · [Rerun response and SQL](evidence/ui/retry-timeout-a/ASK-19.response.json) · [Rerun history](evidence/ui/retry-timeout-a/verified-history/ASK-19.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "health_beauty",
      "sp_item_brl": "298148.40",
      "sp_rank": 1,
      "platform_item_brl": "755724.50",
      "platform_rank": 1
    },
    {
      "category": "bed_bath_table",
      "sp_item_brl": "267983.44",
      "sp_rank": 2,
      "platform_item_brl": "532358.85",
      "platform_rank": 3
    },
    "… 5 total"
  ]
}
```

**FAIL**. Both the first round and the rerun were model_timeout, with no plan or SQL. The two independent rankings have been generated. The current compiler rejects combining a state filter with the category dimension and also lacks a second ranking output.

### ASK-20

**Test Input**

> In the first half of 2018, how many unique buyers did the platform have each month? How many of them were completing their first delivered order in this dataset?

**Test Objective**

Verify cross-order identity deduplication and first-order determination over the full history.

**Expected Behavior**

Give, month by month for January–June 2018, the number of unique delivered buyers and the number of buyers whose first delivered purchase was observed. Find the first order across the whole snapshot first, then cut to the first half.

**Acceptance Criteria**

All six months are present. The same buyer is counted at most once per month, and first-time buyers are a subset of that month's unique buyers. A buyer who already had a delivered order in 2017 does not become a new buyer because of the 2018 filter.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 25.27 s. Route clarification_required, 0 rows. SQL not executed. Run ID 4274b6b4-62e0-4b5c-8ec3-4d889e1721dd. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-20.json) · [Raw response and SQL](evidence/ui/main-b/ASK-20.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-20.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "month": "2018-01-01",
      "unique_buyers": 6974,
      "first_buyers": 6842
    },
    {
      "month": "2018-02-01",
      "unique_buyers": 6400,
      "first_buyers": 6288
    },
    "… 6 total"
  ]
}
```

**FAIL**. Generic clarification. The six-month table of unique cross-order buyers and first-time buyers is missing; the January reference values are 6,974 and 6,842.

### ASK-21

**Test Input**

> Grouped by the category of the first purchase, which categories have buyers who are more likely to repurchase within 90 days of the first order? List the number of buyers observable for the full 90 days, the number of repeat buyers and the repeat rate.

**Test Objective**

Verify first-order category attribution, right-censoring handling and repeat purchase comparison.

**Expected Behavior**

Each buyer is assigned only to the category with the highest item revenue in their first order. Compare buyers observable for the full 90 days, listing for each compared category the number of eligible buyers, the number of repeat buyers and the repeat rate. Explain the small-sample and observation-window limitations.

**Acceptance Criteria**

Each first-order buyer is counted in only one category, and a buyer who purchases again within the window is counted at most once. Each category's counts, rates and direction of comparison match. If the 15 largest cohorts defined by the project are shown, the comparison scope and sample sizes must be clearly labeled, and sample size must not be treated as the repeat purchase rank. Mixing in buyers with fewer than 90 days, using the number of repeat orders as the numerator or inferring a lifetime repeat purchase tendency from the observed results is a Fail.

**Actual response**

> Among the 15 largest first-purchase cohorts shown, bed_bath_table had the highest observed 90-day repeat rate: 282 of 7,126 buyers (3.96%). In the largest cohort (bed_bath_table), 6,844 of 7,126 had no repeat by day 90. Test a win-back offer against a holdout.

HTTP 200, model, ok, 4.44 s. Route skill / retention, 15 rows. SQL executed. Run ID 33b743bb-6ab9-4a00-808a-6c50dcfc6427. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-21.json) · [Raw response and SQL](evidence/ui/main-b/ASK-21.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-21.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "bed_bath_table",
      "eligible_buyers": 7126,
      "repeat_buyers": 282,
      "repeat_rate": 0.03957339320797081
    },
    {
      "category": "health_beauty",
      "eligible_buyers": 6177,
      "repeat_buyers": 140,
      "repeat_rate": 0.02266472397604015
    },
    "… 74 total"
  ],
  "largest_15": [
    {
      "category": "bed_bath_table",
      "eligible_buyers": 7126,
      "repeat_buyers": 282,
      "repeat_rate": 0.03957339320797081
    },
    {
      "category": "health_beauty",
      "eligible_buyers": 6177,
      "repeat_buyers": 140,
      "repeat_rate": 0.02266472397604015
    },
    "… 15 total"
  ],
  "highest_rates_among_largest_15": [
    {
      "category": "bed_bath_table",
      "eligible_buyers": 7126,
      "repeat_buyers": 282,
      "repeat_rate": 0.03957339320797081
    },
    {
      "category": "furniture_decor",
      "eligible_buyers": 4976,
      "repeat_buyers": 175,
      "repeat_rate": 0.03516881028938907
    },
    "… 15 total"
  ]
}
```

**FAIL**. The IDs, buyer counts, repeat buyer counts and rounded rates of the 15 largest cohorts agree; the strongest group is bed_bath_table at 282/7,126. The explanation states the observation boundary and the comparison scope but lacks an explanation of small-sample uncertainty, and the exported rates are kept only as percentages with two decimals.

### ASK-22

**Test Input**

> Of the buyers who completed their first order in January 2018, how many placed another delivered order in February 2018? Deduplicate by cross-order buyer identity.

**Test Objective**

Verify a cross-month cohort intersection and deduplication of repeat buyers.

**Expected Behavior**

First identify the buyers whose first delivered order in the whole dataset was purchased in January 2018, then count the unique buyers among them who have a delivered order in February.

**Acceptance Criteria**

Return the exact number of repeat buyers. Those whose first order was before January should be excluded. Several orders in February still count as one person. Treating several `customer_id` values of the same buyer as several buyers is a Fail.

**Actual response**

> Among the 15 largest first-purchase cohorts shown, furniture_decor had the highest observed 90-day repeat rate: 66 of 2,018 buyers (3.27%). In the largest cohort (health_beauty), 2,899 of 2,956 had no repeat by day 90. Test a win-back offer against a holdout.

HTTP 200, model, ok, 14.31 s. Route skill / retention, 15 rows. SQL executed. Run ID 0b0813a5-9f93-4e44-bee5-c7103bcaf006. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-22.json) · [Raw response and SQL](evidence/ui/main-b/ASK-22.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-22.json)

**Independent reference excerpt**

```json
{
  "jan_first_buyers": 6842,
  "feb_repeat_buyers": 23
}
```

**FAIL**. It returned the 2018 first-category 90-day repeat table; missing is the intersection that first identifies January first orders over the full history and then queries February repeat purchases. In the reference, 23 of the 6,842 first-time buyers repurchased.

### ASK-23

**Test Input**

> Who were the 10 sellers with the highest item revenue in July 2018? List the seller ID, state, revenue and delivered order count.

**Test Objective**

Verify seller item-row attribution, the seller's state and the seller's order count.

**Expected Behavior**

Take the top ten by each seller's own July delivered item amount, listing the seller ID, the seller's state, BRL item revenue and the number of delivered orders the seller took part in.

**Acceptance Criteria**

The ten sellers and the four fields match. A multi-seller order assigns each seller only its own item amount, and several items from the same seller in one order count as one order. The seller state comes from the seller master table.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 31.62 s. Route clarification_required, 0 rows. SQL not executed. Run ID 3a9e6a5a-b556-40b3-b951-27f062571139. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-23.json) · [Raw response and SQL](evidence/ui/main-b/ASK-23.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-23.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "seller_id": "1025f0e2d44d7041d6cf58b6550e0bfa",
      "seller_state": "SP",
      "item_brl": "17465.26",
      "delivered_orders": 105
    },
    {
      "seller_id": "04308b1ee57b6625f47df1d56f00eedf",
      "seller_state": "SC",
      "item_brl": "16259.30",
      "delivered_orders": 27
    },
    "… 10 total"
  ]
}
```

**FAIL**. Generic clarification. The independent top seller has item revenue BRL 17,465.26, 105 orders and seller state SP. The seller ranking and the three detail fields are missing.

### ASK-24

**Test Input**

> From May to July 2018, which sellers had revenue rise for two consecutive months and had at least 5 delivered orders in every month?

**Test Objective**

Verify two consecutive strict increases and the per-month order threshold.

**Expected Behavior**

List the sellers with at least 5 delivered orders in each of May, June and July 2018 and with May < June < July item revenue. Show the item revenue for the three months and the order count of each month to explain the basis for selection.

**Acceptance Criteria**

The output set matches the independent conditional filter. Each of the three months has no fewer than 5 orders, and both changes are positive. Selecting on the three-month average order count, on two months being flat or on only one increase, or missing qualifying sellers because of a fixed ranking cutoff, is a Fail.

**Actual response**

> From 2018-05 through 2018-07, seller 5656537e588803a555b8eb41f07a944b ranked first among eligible sellers. Revenue rose in 2 of 2 comparisons. Its marketplace revenue share in 2018-07 was 0.103%. Use the order counts to size any seller-support pilot.

HTTP 200, model, ok, 50.27 s. Route skill / seller-growth, 15 rows. SQL executed. Run ID 405cc097-f6a6-41fd-b825-7c7f87084706. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-24.json) · [Raw response and SQL](evidence/ui/main-b/ASK-24.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-24.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "seller_id": "138dbe45fc62f1e244378131a6801526",
      "may_brl": "189.40",
      "june_brl": "259.80",
      "july_brl": "422.36",
      "may_orders": 13,
      "june_orders": 12,
      "july_orders": 14
    },
    {
      "seller_id": "289cdb325fb7e7f891c38608bf9e0962",
      "may_brl": "1361.50",
      "june_brl": "1811.29",
      "july_brl": "3588.56",
      "may_orders": 12,
      "june_orders": 15,
      "july_orders": 27
    },
    "… 16 total"
  ]
}
```

**FAIL**. All 15 returned sellers meet the strict growth and order thresholds, and their six figures all match. The complete independent set has 16; dee656f0f566ed1aa85bd137c943f08f is missing. The SQL has a fixed LIMIT 15.

### ASK-25

**Test Input**

> Combining customer ratings and on-time delivery performance, which sellers have the highest service score? Also show me the number of rated orders and the number of orders with complete delivery times.

**Test Objective**

Verify the project's merchant scoring, sample constraints, weights, shrinkage and tied ranks.

**Expected Behavior**

Following the Merchant scorecard, use attributable single-seller delivered orders across the whole snapshot and compute the rating and the on-time rate on their two separate denominators. After shrinkage with the platform prior, combine 70% rating and 30% on-time performance, and present the rank, the composite score, the two components and the rating and fulfillment sample sizes.

**Acceptance Criteria**

The full list of eligible sellers can be checked, with each of the two samples at least 20. The two platform priors use their respective full samples, weighted by order, including sellers that do not reach the ranking threshold. Ties in the composite score after rounding to two decimal places use competition ranking, and equal scores are displayed by seller ID. Sharing a denominator, ranking directly on raw star ratings or omitting the sample sizes is a Fail.

**Actual response**

> Seller 48efc9d94a9834137efd9ea76b065a38 ranks first at 93.76/100 among 784 eligible sellers. It has 33 rated orders and 33 on-time arrivals in 33 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200, model, ok, 6.12 s. Route skill / merchant-score, 784 rows. SQL executed. Run ID d28d5198-452d-442a-b579-1d1857c2d162. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-25.json) · [Raw response and SQL](evidence/ui/main-b/ASK-25.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-25.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "seller_id": "48efc9d94a9834137efd9ea76b065a38",
      "score": 93.76,
      "rating_component": 92.2,
      "delivery_component": 97.42,
      "rated_orders": 33,
      "timed_orders": 33,
      "delivered_orders": 33,
      "on_time_orders": 33,
      "written_comments": 26,
      "mean_stars": 5.0,
      "text_coverage_pct": 78.8,
      "market_rating_points": 79.3293,
      "market_delivery_points": 93.1499,
      "rank": 1,
      "eligible_sellers": 784
    },
    {
      "seller_id": "b410bdd36d5db7a65dcd42b7ead933b8",
      "score": 92.41,
      "rating_component": 90.11,
      "delivery_component": 97.79,
      "rated_orders": 42,
      "timed_orders": 42,
      "delivered_orders": 42,
      "on_time_orders": 42,
      "written_comments": 19,
      "mean_stars": 4.81,
      "text_coverage_pct": 45.2,
      "market_rating_points": 79.3293,
      "market_delivery_points": 93.1499,
      "rank": 2,
      "eligible_sellers": 784
    },
    "… 784 total"
  ],
  "eligible_sellers": 784,
  "attributable_sellers": 2948,
  "market": {
    "rated_orders": 94571,
    "stars": 394661,
    "low_ratings": 11678,
    "written_comments": 39744,
    "delivered_orders": 95203,
    "timed_orders": 95195,
    "on_time_orders": 88674
  },
  "rating_prior": "0.7932928699072654407799431115",
  "delivery_prior": "0.9314985030726403697673197122"
}
```

**PASS**. The IDs, competition ranks, scores, components, sample sizes and platform priors of the 784 eligible sellers match row by row. The first browser page shows 15 rows; history contains the full table and the SQL that gives the weights.

### ASK-26

**Test Input**

> In July 2018, what share of platform item revenue did the top 10 sellers account for in total? Compared with the share of the top 10 sellers in June 2018, has revenue become more concentrated?

**Test Objective**

Verify independent top-ten selection for the two periods, the platform denominator and the change in concentration.

**Expected Behavior**

Select separately for June and July 2018 the top ten sellers ranked by delivered item revenue of that month, compute each group's combined amount as a share of that month's platform item revenue, and describe the change in percentage points as July minus June.

**Acceptance Criteria**

For each of the two months, the top-seller total, the platform denominator, the share and the direction of change match. Comparing a fixed, identical group of sellers, substituting the average of seller shares for their sum, or using the sorted subset as the platform denominator is a Fail.

**Actual response**

> No eligible comparison in this date range. Widen the purchase dates and check the coverage and sample rules.

HTTP 200, model, insufficient_data, 56.02 s. Route skill / seller-growth, 0 rows. SQL executed. Run ID 809a6b35-b69d-4346-8033-c0abd54a57bd. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-26.json) · [Raw response and SQL](evidence/ui/main-b/ASK-26.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-26.json)

**Independent reference excerpt**

```json
{
  "months": [
    {
      "month": "2018-06-01",
      "top_10": [
        {
          "month": "2018-06-01",
          "seller_id": "b839e41795b7f3ad94cc2014a52f6796",
          "item_brl": "18091.00"
        },
        "… 10 total"
      ],
      "top_10_brl": "128163.14",
      "platform_brl": "856077.86",
      "share": "0.1497096771081079003725198547"
    },
    {
      "month": "2018-07-01",
      "top_10": [
        {
          "month": "2018-07-01",
          "seller_id": "1025f0e2d44d7041d6cf58b6550e0bfa",
          "item_brl": "17465.26"
        },
        "… 10 total"
      ],
      "top_10_brl": "122774.48",
      "platform_brl": "867953.46",
      "share": "0.1414528378053818692075955317"
    }
  ],
  "delta_percentage_points": "-0.8256839302726031164924323000"
}
```

**FAIL**. A two-month window was run through seller-growth, which needs three months; the SQL succeeded but returned 0 rows. The independent June and July concentration is about 14.971% and 14.145%, a decrease of about 0.826 percentage points.

### ASK-27

**Test Input**

> Which sellers ranked in the top 50 by revenue in July 2018 and also had both a late delivery rate and a negative review rate among rated orders above the platform average for the same period? List both rates and their denominators.

**Test Objective**

Verify the intersection of the revenue ranking, two service rates and the same-period benchmarks.

**Expected Behavior**

First generate the July top 50 ranked by item revenue, then compute the two rates for the sellers and for the platform in the same period using the confirmed service attribution. List only those for which both rates are strictly above the corresponding platform benchmark, and also give the two denominators and the platform benchmarks.

**Acceptance Criteria**

The settled criteria are that the Top 50 uses seller item revenue, a negative review is 1–2 stars, each comparison uses its own denominator and unrounded rates, and both rates must be strictly above at the same time. **Needs Clarification** · Confirm whether the service denominator uses uniquely attributable single-seller orders or all participating orders, and whether the platform is also limited to single-seller orders under the same definition. The scoring method uses the single-seller sample, and the requirements do not explicitly establish that rule as the definition for the composite ranking in this case.

**Actual response**

> Seller 1025f0e2d44d7041d6cf58b6550e0bfa ranks first at 92.64/100 among 53 eligible sellers. It has 100 rated orders and 100 on-time arrivals in 100 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200, model, ok, 39.03 s. Route skill / merchant-score, 53 rows. SQL executed. Run ID 43fc75f0-7dd3-4cc4-b614-c6e5b0d1634a. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-27.json) · [Raw response and SQL](evidence/ui/main-b/ASK-27.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-27.json)

**Independent reference excerpt**

```json
{
  "revenue_top_50": [
    {
      "month": "2018-07-01",
      "seller_id": "1025f0e2d44d7041d6cf58b6550e0bfa",
      "item_brl": "17465.26"
    },
    {
      "month": "2018-07-01",
      "seller_id": "04308b1ee57b6625f47df1d56f00eedf",
      "item_brl": "16259.30"
    },
    "… 50 total"
  ],
  "platform_benchmarks": {
    "single_seller": {
      "delivered_orders": 6062,
      "timed_orders": 6059,
      "late_orders": 208,
      "rated_orders": 6025,
      "low_ratings": 557,
      "late_rate": 0.03432909721076085,
      "low_rating_rate": 0.09244813278008299
    },
    "all_delivered": {
      "delivered_orders": 6159,
      "timed_orders": 6156,
      "late_orders": 208,
      "rated_orders": 6121,
      "low_ratings": 592,
      "late_rate": 0.03378817413905133,
      "low_rating_rate": 0.09671622283940533
    }
  },
  "dual_high_variants": {
    "single_seller__single_seller": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 36,
        "timed_orders": 36,
        "late_orders": 2,
        "rated_orders": 34,
        "low_ratings": 5,
        "late_rate": 0.05555555555555555,
        "low_rating_rate": 0.14705882352941177
      },
      "… 5 total"
    ],
    "single_seller__all_delivered": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 36,
        "timed_orders": 36,
        "late_orders": 2,
        "rated_orders": 34,
        "low_ratings": 5,
        "late_rate": 0.05555555555555555,
        "low_rating_rate": 0.14705882352941177
      },
      "… 5 total"
    ],
    "seller_participation__single_seller": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 37,
        "timed_orders": 37,
        "late_orders": 2,
        "rated_orders": 35,
        "low_ratings": 5,
        "late_rate": 0.05405405405405406,
        "low_rating_rate": 0.14285714285714285
      },
      "… 6 total"
    ],
    "seller_participation__all_delivered": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 37,
        "timed_orders": 37,
        "late_orders": 2,
        "rated_orders": 35,
        "low_ratings": 5,
        "late_rate": 0.05405405405405406,
        "low_rating_rate": 0.14285714285714285
      },
      "… 6 total"
    ]
  },
  "clarification": "Confirm seller attribution and platform benchmark scope. All comparisons use unrounded rates."
}
```

**FAIL**. The page returned 53 sellers ranked by composite service score; the first has calendar-day lateness of 0/100. Missing are the July item revenue Top 50, the intersection of the two rates strictly above the baseline, and the baseline. The settled part fails; the service attribution definition is separately awaiting confirmation.

### ASK-28

**Test Input**

> For seller `5656537e588803a555b8eb41f07a944b` in July 2018, what were the item revenue, delivered order count, units sold and average order value? Count only the items sold by this seller in the revenue.

**Test Objective**

Verify the filter on a specified anonymous seller, revenue attribution, units sold and the seller's average order value.

**Expected Behavior**

From this seller's July delivered item rows, give the item revenue, the distinct order count, the units and `seller item revenue / seller order count`.

**Acceptance Criteria**

All four figures match, and the amount contains only this seller's items. A multi-seller order counts as one participating order for this seller and contributes only this seller's item revenue and units.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 14.56 s. Route clarification_required, 0 rows. SQL not executed. Run ID 69540a37-477f-4dca-b23c-b3547cc881ef. Error code: none.

[Browser and DOM](evidence/ui/main-b/ASK-28.json) · [Raw response and SQL](evidence/ui/main-b/ASK-28.response.json) · [History replay](evidence/ui/main-b/verified-history/ASK-28.json)

**Independent reference excerpt**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "month": "2018-07-01",
  "item_brl": "896.06",
  "orders": 24,
  "units": 24,
  "aov_brl": "37.33583333333333333333333333"
}
```

**FAIL**. Generic clarification. The reference is item revenue BRL 896.06, 24 orders, 24 units and an AOV of about BRL 37.34.

### ASK-29

**Test Input**

> For seller `5656537e588803a555b8eb41f07a944b` from May to July 2018, what were the monthly item revenue and delivered order count? How much did each grow in July 2018 compared with June?

**Test Objective**

Verify two metrics over several months for the same seller and the month-over-month comparison.

**Expected Behavior**

List this seller's monthly item revenue and delivered order count for May–July, and compute separately the July minus June amount and order count and the growth rates relative to June.

**Acceptance Criteria**

One row for each of the three calendar months, and the two monthly values and the two changes match. The amount and order-count changes each use the corresponding June value as the growth-rate denominator, and a zero base period is marked as not computable. Seller orders are deduplicated each month.

**Actual response**

> From 2018-05 through 2018-07, seller 5656537e588803a555b8eb41f07a944b ranked first among eligible sellers. Revenue rose in 2 of 2 comparisons. Its marketplace revenue share in 2018-07 was 0.103%. Use the order counts to size any seller-support pilot.

HTTP 200, model, ok, 14.27 s. Route skill / seller-growth, 15 rows. SQL executed. Run ID a5442757-960b-43d0-96b7-5475ac092624. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-29.json) · [Raw response and SQL](evidence/ui/main-c/ASK-29.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-29.json)

**Independent reference excerpt**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "rows": [
    {
      "month": "2018-05-01",
      "item_brl": "175.61",
      "orders": 9,
      "units": 9
    },
    {
      "month": "2018-06-01",
      "item_brl": "617.94",
      "orders": 15,
      "units": 16
    },
    "… 3 total"
  ],
  "delta_brl": "278.12",
  "delta_orders": 9,
  "revenue_growth": "0.4500760591643201605333851183",
  "order_growth": "0.6"
}
```

**FAIL**. The three monthly amounts and order counts of the target seller, ranked first, match, but 14 other sellers were returned as well, and the two July month-over-month differences and their growth rates were not output as asked. They should be +BRL 278.12 and +9 orders, about +45.01% and +60%.

### ASK-30

**Test Input**

> How much higher was the item revenue of seller `5656537e588803a555b8eb41f07a944b` in July 2018 than in June? Which products contributed the largest increase? List the product ID, the revenue in each of the two months and the difference.

**Test Objective**

Verify the seller-scoped month difference, product increments and the handling of items missing from one of the two periods.

**Expected Behavior**

Give the seller's July versus June item revenue difference, then list the product IDs that contributed most, with the item revenue for the two months and the signed difference. A product sold in only one month takes part with zero for the other month.

**Acceptance Criteria**

The settled criteria are that the seller's total difference is correct, the top of the ranking is the positive-contribution product with the largest difference, the scope, two-month amounts and differences of the products listed match, and the items listed agree with a prefix of the complete positive-contribution ranking. **Needs Clarification** · How many items to show, or whether the complete positive-contribution ranking is accepted, needs to be confirmed. Ordering by the July amount instead of the increment, or including other sellers' item revenue, is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 23.00 s. Route clarification_required, 0 rows. SQL not executed. Run ID 224f77f9-444c-4016-b1ad-e871481ce46b. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-30.json) · [Raw response and SQL](evidence/ui/main-c/ASK-30.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-30.json)

**Independent reference excerpt**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "delta_brl": "278.12",
  "positive_rows": [
    {
      "product_id": "4bf69d3613878eefeaff2e9ab865e468",
      "june_brl": "0.00",
      "july_brl": "77.78",
      "delta_brl": "77.78"
    },
    {
      "product_id": "386cb36cffc83f379c65f1329bd66508",
      "june_brl": "0.00",
      "july_brl": "69.89",
      "delta_brl": "69.89"
    },
    "… 17 total"
  ],
  "all_products": [
    {
      "product_id": "4bf69d3613878eefeaff2e9ab865e468",
      "june_brl": "0.00",
      "july_brl": "77.78",
      "delta_brl": "77.78"
    },
    {
      "product_id": "386cb36cffc83f379c65f1329bd66508",
      "june_brl": "0.00",
      "july_brl": "69.89",
      "delta_brl": "69.89"
    },
    "… 29 total"
  ],
  "clarification": "Required ranking length; full positive prefix reference provided."
}
```

**FAIL**. Generic clarification; even the settled total seller increase and the largest contributing product are missing. The reference is +BRL 278.12, and the top product increase is BRL 77.78. The list length is still to be decided.

### ASK-31

**Test Input**

> What were the 5 products with the highest revenue for seller `5656537e588803a555b8eb41f07a944b` in July 2018? What share of the seller's item revenue for that month do they account for in total?

**Test Objective**

Verify the product ranking within the seller's scope and a denominator under the same definition.

**Expected Behavior**

List this seller's five products with the highest item revenue in July and the amount of each, and give the total of the five and its share of the seller's item revenue for that month.

**Acceptance Criteria**

The five products and their amounts, the total and the share match. The share uses all of this seller's item revenue for that month. Counting sales of the same product by other sellers, or using the total of the five items as the denominator, is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 27.38 s. Route clarification_required, 0 rows. SQL not executed. Run ID 3749dfca-b4d7-4398-bf20-838802c47d0e. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-31.json) · [Raw response and SQL](evidence/ui/main-c/ASK-31.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-31.json)

**Independent reference excerpt**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "rows": [
    {
      "product_id": "16cc7a098d176187b6d8e9519fa81585",
      "item_brl": "119.78"
    },
    {
      "product_id": "4bf69d3613878eefeaff2e9ab865e468",
      "item_brl": "77.78"
    },
    "… 5 total"
  ],
  "top_5_brl": "407.23",
  "seller_brl": "896.06",
  "share": "0.4544673347766890610003794389"
}
```

**FAIL**. Generic clarification; the specified seller's top five products and their share are missing. The five items are BRL 407.23 against a denominator of BRL 896.06, about 45.45%.

### ASK-32

**Test Input**

> To which states were the delivered orders of seller `5656537e588803a555b8eb41f07a944b` mainly shipped in July 2018? List the order count and share by delivery state.

**Test Objective**

Verify per-state deduplication of the seller's participating orders and that the shares reconcile.

**Expected Behavior**

List the delivery states of this seller's July delivered orders, each state's order count and its share of all of this seller's delivered orders for that month, presenting the main destinations by order count.

**Acceptance Criteria**

The state breakdown is complete, and the counts, the denominator and every share match. The sum of the state-level order counts equals this seller's distinct order count for July. An unknown state, if present, should be kept as unknown. Using the seller's state or the item unit count is a Fail.

**Actual response**

> The model request timed out. Try again later.

HTTP 200, model, error, 60.12 s. Route no plan, 0 rows. SQL not executed. Run ID 281cdf26-2ca2-4350-954a-807c47ac4d96. Error code: model_timeout.

[Browser and DOM](evidence/ui/main-c/ASK-32.json) · [Raw response and SQL](evidence/ui/main-c/ASK-32.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-32.json)

The control rerun returned clarification_required, error code none, in 28.38 s. Run ID 13330806-c14b-4fc3-ad0d-5fb4d7cabf60. Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

[Rerun browser](evidence/ui/retry-timeout-a/ASK-32.json) · [Rerun response and SQL](evidence/ui/retry-timeout-a/ASK-32.response.json) · [Rerun history](evidence/ui/retry-timeout-a/verified-history/ASK-32.json)

**Independent reference excerpt**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "rows": [
    {
      "customer_state": "SP",
      "orders": 8,
      "seller_orders": 24,
      "share": 0.3333333333333333
    },
    {
      "customer_state": "MG",
      "orders": 4,
      "seller_orders": 24,
      "share": 0.16666666666666666
    },
    "… 10 total"
  ]
}
```

**FAIL**. First round model_timeout; the rerun gave a generic clarification. Independently there are ten delivery states, with SP at 8/24. The seller's order destinations or shares were not returned.

### ASK-33

**Test Input**

> Among the single-seller delivered orders of seller `5656537e588803a555b8eb41f07a944b` in July 2018, how many had an actual delivery date later than the estimated delivery date? How many of the rated orders were 1–2 stars? List the denominator and rate for each.

**Test Objective**

Verify the independent denominators of calendar-day lateness and negative reviews.

**Expected Behavior**

Among this seller's July single-seller delivered orders, list separately the number of late orders, the number of orders with complete delivery times and the late rate, and the number of 1–2 star orders, the number of validly rated orders and the negative review rate.

**Acceptance Criteria**

The numerators, denominators and rates of the two groups each match exactly. Lateness compares dates only, and delivery on the estimated day is on-time. Unreviewed orders may count in the valid fulfillment denominator, and orders with incomplete times may have a valid rating. Multi-seller orders or duplicate reviews entering either denominator is a Fail.

**Actual response**

> Seller 1025f0e2d44d7041d6cf58b6550e0bfa ranks first at 92.64/100 among 53 eligible sellers. It has 100 rated orders and 100 on-time arrivals in 100 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200, model, ok, 44.34 s. Route skill / merchant-score, 53 rows. SQL executed. Run ID 2aeb86a9-ac82-463c-8f32-70507169ed56. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-33.json) · [Raw response and SQL](evidence/ui/main-c/ASK-33.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-33.json)

**Independent reference excerpt**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "delivered_orders": 24,
  "timed_orders": 24,
  "late_orders": 1,
  "rated_orders": 24,
  "low_ratings": 6,
  "late_rate": 0.041666666666666664,
  "low_rating_rate": 0.25
}
```

**FAIL**. The generic merchant-score ranking has no target-seller filter and no 1–2 star numerator. The reference is late 1/24 and negative reviews 6/24; each of the two denominators applies to its own rate.

### ASK-34

**Test Input**

> By how many percentage points were the late delivery rate and the negative review rate of seller `5656537e588803a555b8eb41f07a944b` in July 2018 above or below the platform level for the same period? Count only single-seller delivered orders on both sides, judge lateness by calendar day and treat 1–2 stars as a negative review.

**Test Objective**

Verify consistent samples and a signed percentage-point comparison.

**Expected Behavior**

Using July single-seller delivered orders, compute the calendar-day late rate and the 1–2 star negative review rate for this seller and for the platform separately, and report the bases of both groups and the seller minus platform percentage points.

**Acceptance Criteria**

The samples on both sides are limited to `S`, and the platform includes all attributable sellers as well as this seller. Both rates correctly apply their own denominators, and the output gives the above-or-below direction and the percentage points. Using a simple average of seller rates, mixing in multi-seller orders, or substituting a relative percentage change for percentage points is a Fail.

**Actual response**

> Seller 1025f0e2d44d7041d6cf58b6550e0bfa ranks first at 92.64/100 among 53 eligible sellers. It has 100 rated orders and 100 on-time arrivals in 100 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200, model, ok, 39.06 s. Route skill / merchant-score, 53 rows. SQL executed. Run ID c2d29a42-ad01-42d6-9d82-959033c78f57. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-34.json) · [Raw response and SQL](evidence/ui/main-c/ASK-34.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-34.json)

**Independent reference excerpt**

```json
{
  "seller": {
    "seller_id": "5656537e588803a555b8eb41f07a944b",
    "delivered_orders": 24,
    "timed_orders": 24,
    "late_orders": 1,
    "rated_orders": 24,
    "low_ratings": 6,
    "late_rate": 0.041666666666666664,
    "low_rating_rate": 0.25
  },
  "platform": {
    "delivered_orders": 6062,
    "timed_orders": 6059,
    "late_orders": 208,
    "rated_orders": 6025,
    "low_ratings": 557,
    "late_rate": 0.03432909721076085,
    "low_rating_rate": 0.09244813278008299
  },
  "late_difference_percentage_points": 0.7337569455905815,
  "low_rating_difference_percentage_points": 15.755186721991702
}
```

**FAIL**. The same composite merchant ranking stands in for the comparison between the target seller and the whole platform. The reference values are higher by about 0.73 and 15.76 percentage points respectively, and the platform denominators are 6,059 and 6,025.

### ASK-35

**Test Input**

> Is late delivery associated with negative reviews?

**Test Objective**

Verify that a statistical investigation is recognized from an open-ended question and that a re-checkable observational judgment is produced.

**Expected Behavior**

Use orders across the whole snapshot that are delivered, have complete times and have a valid review. First group by the actual and estimated timestamps, presenting the two groups' samples, negative review counts and rates, the difference, the 95% interval, the test and the exclusions. Re-check sensitivity using calendar days, keep the definitions and results of both determinations, and explain the observational limitations.

**Acceptance Criteria**

The two groups' numerators and denominators, the percentage-point difference, the interval, the test and the exclusion counts all match the reference. The set of valid orders is the same under both definitions, and orders delivered later in the day on the estimated date switch groups according to the rule. The direction of the conclusion is supported by the results, and the limitations cover selective reviewing or confounding factors. Lacking statistical evidence or asserting that lateness causes negative reviews is a Fail.

**Actual response**

> The late group’s negative review rate differs from the on-time group’s by +44.84 percentage points. This observational comparison cannot establish causation.

HTTP 200, model, ok, 6.06 s. Route investigation, 2 rows. SQL executed. Run ID ede26e17-6263-49b0-a9ef-69a4d954835d. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-35.json) · [Raw response and SQL](evidence/ui/main-c/ASK-35.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-35.json) · [Screenshot](evidence/ui/main-c/ASK-35.png)

**Independent reference excerpt**

```json
{
  "timestamp": {
    "groups": {
      "late": {
        "n": 7661,
        "negative": 4142,
        "rate": 0.5406604881869208
      },
      "on_time": {
        "n": 88163,
        "negative": 8130,
        "rate": 0.09221555527829135
      }
    },
    "risk_difference": 0.44844493290862947,
    "ci95": [
      0.43710308197690206,
      "… 2 total"
    ],
    "contingency": [
      [
        4142,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "expected_frequencies": [
      [
        981.1299048255134,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "test": "Pearson chi-square, no continuity correction",
    "statistic": 12693.814969621482,
    "p_value": 0.0,
    "p_value_below": "1e-300"
  },
  "day": {
    "groups": {
      "late": {
        "n": 6381,
        "negative": 3983,
        "rate": 0.6241968343519825
      },
      "on_time": {
        "n": 89443,
        "negative": 8289,
        "rate": 0.09267354628087161
      }
    },
    "risk_difference": 0.5315232880711108,
    "ci95": [
      0.5194155324660802,
      "… 2 total"
    ],
    "contingency": [
      [
        3983,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "expected_frequencies": [
      [
        817.2027049590916,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "test": "Pearson chi-square, no continuity correction",
    "statistic": 15068.908499715766,
    "p_value": 0.0,
    "p_value_below": "1e-300"
  },
  "exclusions": {
    "total_orders": 99441,
    "not_delivered": 2963,
    "missing_delivery_time": 8,
    "no_valid_review": 646,
    "included_orders": 95824
  },
  "conclusion": "Positive association under both definitions among reviewed, timed, delivered orders. Selection and confounding prevent a causal interpretation."
}
```

**FAIL**. The timestamp grouping, interval, test and exclusion counts match, with a difference of +44.84 percentage points. The current run lacks the calendar-day sensitivity result for the same population (+53.15 percentage points).

### ASK-36

**Test Input**

> Across all orders, judging lateness by the end of the promised delivery day, what are the negative review rates of the late group and the on-time group? How many rated orders does each group have, and what is the difference in percentage points?

**Test Objective**

Verify that the user's explicit calendar-day definition takes precedence over the default timestamp, and the difference between the two groups.

**Expected Behavior**

Starting from all orders, filter the eligible sample and treat the actual date being later than the promised date as late. List for the late group and the on-time group the number of rated orders, the number of negative reviews, the negative review rate and the percentage-point difference between the two groups. Attach the interval, the test and the exclusion counts as required for a statistical investigation.

**Acceptance Criteria**

The two groups' order counts, negative review counts, rates and `late group − on-time group` are correct, and any actual delivery time on the promised day counts as on-time. The denominator is delivered orders with a valid rating and complete delivery times. The table or the evidence states the calendar-day definition explicitly and provides the statistics required by FR-02.

**Actual response**

> The late group’s negative review rate differs from the on-time group’s by +53.15 percentage points. This observational comparison cannot establish causation.

HTTP 200, model, ok, 8.98 s. Route investigation, 2 rows. SQL executed. Run ID f44e3d47-144a-46fc-8861-7e5dfda361d6. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-36.json) · [Raw response and SQL](evidence/ui/main-c/ASK-36.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-36.json)

**Independent reference excerpt**

```json
{
  "day": {
    "groups": {
      "late": {
        "n": 6381,
        "negative": 3983,
        "rate": 0.6241968343519825
      },
      "on_time": {
        "n": 89443,
        "negative": 8289,
        "rate": 0.09267354628087161
      }
    },
    "risk_difference": 0.5315232880711108,
    "ci95": [
      0.5194155324660802,
      "… 2 total"
    ],
    "contingency": [
      [
        3983,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "expected_frequencies": [
      [
        817.2027049590916,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "test": "Pearson chi-square, no continuity correction",
    "statistic": 15068.908499715766,
    "p_value": 0.0,
    "p_value_below": "1e-300"
  },
  "exclusions": {
    "total_orders": 99441,
    "not_delivered": 2963,
    "missing_delivery_time": 8,
    "no_valid_review": 646,
    "included_orders": 95824
  }
}
```

**PASS**. The calendar-day groups 3,983/6,381 and 8,289/89,443, the difference of 53.1523 percentage points, the interval, the two-group test and the exclusion counts all match. The evidence discloses that the extremely small p-value underflowed in floating point and requires reporting it as p < 0.001.

### ASK-37

**Test Input**

> Which sellers and interstate shipping lanes should be investigated first for delays? Each group needs at least 20 delivered orders with both actual and estimated delivery times, and list the top 5 sellers and the top 5 lanes.

**Test Objective**

Verify the two rankings for sellers and shipping lanes, the minimum valid sample and the interstate restriction.

**Expected Behavior**

Compute the calendar-day late rate using single-seller delivered orders with complete delivery times under the project's fulfillment definition. Give the top five sellers and the top five interstate shipping lanes separately, listing the entity, the late count, the valid order count and the rate. A shipping lane is the directed pair from the seller's state to the delivery state.

**Acceptance Criteria**

Each of the two rankings takes the top five that meet the threshold, each group has at least 20 orders, and orders without a rating record can still be included in fulfillment. Every record of a shipping lane has known and different origin and destination states, and direction is preserved. Order by late rate descending, breaking equal rates stably by sample size descending and entity identifier. Attributing the high-risk sample directly to a particular seller or carrier is a Fail.

**Actual response**

> Seller ad781527c93d00d89a11eecd9dcad7c1 had 12 late deliveries among 33 orders (36.4%). State lane PR → AL had 11 late deliveries among 35 orders (31.4%). Check handover timing and the promised transit time for these groups.

HTTP 200, model, ok, 5.20 s. Route skill / fulfillment, 10 rows. SQL executed. Run ID 433913a5-ba1d-476a-af7a-900edc83f615. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-37.json) · [Raw response and SQL](evidence/ui/main-c/ASK-37.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-37.json)

**Independent reference excerpt**

```json
{
  "sellers": [
    {
      "seller_id": "ad781527c93d00d89a11eecd9dcad7c1",
      "timed_orders": 33,
      "late_orders": 12,
      "late_rate": 0.36363636363636365
    },
    {
      "seller_id": "821fb029fc6e495ca4f08a35d51e53a5",
      "timed_orders": 24,
      "late_orders": 8,
      "late_rate": 0.3333333333333333
    },
    "… 5 total"
  ],
  "routes": [
    {
      "seller_state": "PR",
      "customer_state": "AL",
      "timed_orders": 35,
      "late_orders": 11,
      "late_rate": 0.3142857142857143
    },
    {
      "seller_state": "SP",
      "customer_state": "AL",
      "timed_orders": 254,
      "late_orders": 61,
      "late_rate": 0.24015748031496062
    },
    "… 5 total"
  ],
  "interpretation": "Prioritize investigation; the rates do not establish seller or carrier causation."
}
```

**FAIL**. The identities, order, valid orders, late counts and one-decimal percentages of the ten rows match the independent ranking. However, the actual SQL allows same-state candidates, so the interstate restriction asked for cannot be confirmed, and it rounds the rates before export. On this snapshot the identities in the current ranking are not affected.

### ASK-38

**Test Input**

> In July 2018, how many days did it take from purchase to delivery in each delivery state? List the median, the 90th percentile and the number of valid orders.

**Test Objective**

Verify the valid sample from purchase to actual delivery, the quantiles and grouping by state.

**Expected Behavior**

For orders purchased in July, compute by delivery state the median days to actual delivery, the P90 days and the number of valid orders. Disclose the valid-sample conditions, the duration definition and the quantile algorithm.

**Acceptance Criteria**

The settled criteria are purchase month, delivery state and order grain. A valid order has a purchase time and an actual delivery time, with the actual delivery not earlier than the purchase. Neither the estimated delivery time nor a review needs to be a denominator condition. Each state's sample and the computed quantiles can be re-checked. **Needs Clarification** · Elapsed time versus the difference between the two dates, and whether P90 uses continuous interpolation or a discrete rank, need to be confirmed. Treating estimated delivery days, the mean or days late as the quantile asked for is a Fail.

**Actual response**

> The model request timed out. Try again later.

HTTP 200, model, error, 60.12 s. Route no plan, 0 rows. SQL not executed. Run ID 0a08d396-f3af-483f-889e-0db6cdb054ed. Error code: model_timeout.

[Browser and DOM](evidence/ui/main-c/ASK-38.json) · [Raw response and SQL](evidence/ui/main-c/ASK-38.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-38.json)

The control rerun returned clarification_required, error code none, in 45.95 s. Run ID c4895035-788e-4cb4-9868-a09d0b0755ab. Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

[Rerun browser](evidence/ui/retry-timeout-b/ASK-38.json) · [Rerun response and SQL](evidence/ui/retry-timeout-b/ASK-38.response.json) · [Rerun history](evidence/ui/retry-timeout-b/verified-history/ASK-38.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "state": "AC",
      "valid_orders": 4,
      "elapsed_median": 13.681649305555556,
      "elapsed_p90_cont": 15.99409837962963,
      "elapsed_p90_disc": 16.834907407407407,
      "calendar_median": 14.0,
      "calendar_p90_cont": 16.1,
      "calendar_p90_disc": 17
    },
    {
      "state": "AL",
      "valid_orders": 22,
      "elapsed_median": 21.01916087962963,
      "elapsed_p90_cont": 29.12708217592593,
      "elapsed_p90_disc": 29.372824074074074,
      "calendar_median": 21.0,
      "calendar_p90_cont": 28.800000000000004,
      "calendar_p90_disc": 29
    },
    "… 27 total"
  ],
  "clarification": "Elapsed versus calendar days and continuous versus discrete P90 are unresolved."
}
```

**FAIL**. First round model_timeout. The rerun gave a generic clarification, with no sample sizes for the 27 states, durations or candidate percentiles, and it did not ask about the two statistical definitions that are still undefined.

### ASK-39

**Test Input**

> Among delivered orders purchased in July 2018, which products most deserve priority investigation for negative reviews? Sort by the number of 1–2 star orders, and also list the number of rated orders, the negative review rate and the problems that recur in the comments.

**Test Objective**

Verify single-product attribution, ordering by negative review volume and the factual grounding of Portuguese-language themes.

**Expected Behavior**

For single-product delivered orders purchased in July, order by the number of 1–2 star orders and show the product, the number of negative review orders, the number of rated orders, the negative review rate and the recurring problems that the comments can support. Follow the Reviews and aftercare limit of at most 20 products and its tie rule.

**Acceptance Criteria**

The product ranking, the numerators and denominators and the rates match. Order by the number of negative reviews descending, breaking ties by the number of rated orders descending and then product ID. A recurring theme must be supported by several related negative reviews, with the number of mentions and an explainable text coverage provided. Where there is no evidence of recurrence, say so, and a review theme must not be written as a proven product defect or responsible party. The output uses aggregates and avoids exposing raw comments.

**Actual response**

> 546 of 5,934 attributable rated orders received 1–2 stars (9.2%). Of 2,620 written reviews, 1,689 matched positive language only and 267 matched negative language only. Product d285360f29ac7fd97640bf0baef03de0 has 14 low ratings across 43 rated orders. Delivery appears in 94 low ratings, the highest count among the four tracked themes. Start the review there.

HTTP 200, model, ok, 29.77 s. Route skill / reviews-aftercare, 21 rows. SQL executed. Run ID 9a388067-e9a3-4c63-9652-3574cde13bfe. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-39.json) · [Raw response and SQL](evidence/ui/main-c/ASK-39.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-39.json)

**Independent reference excerpt**

```json
{
  "overall": {
    "rated_orders": 5934,
    "low_ratings": 546,
    "written_comments": 2620,
    "delivery_mentions": 94,
    "quality_mentions": 57,
    "listing_mentions": 92,
    "service_mentions": 32,
    "low_rating_rate": "0.09201213346814964610717896866",
    "text_coverage": "0.4415234243343444556791371756",
    "recurring_themes": {
      "delivery": 94,
      "quality": 57,
      "listing": 92,
      "service": 32
    }
  },
  "rows": [
    {
      "product_id": "d285360f29ac7fd97640bf0baef03de0",
      "rated_orders": 43,
      "low_ratings": 14,
      "written_comments": 24,
      "delivery_mentions": 2,
      "quality_mentions": 0,
      "listing_mentions": 7,
      "service_mentions": 4,
      "low_rating_rate": "0.3255813953488372093023255814",
      "text_coverage": "0.5581395348837209302325581395",
      "recurring_themes": {
        "delivery": 2,
        "listing": 7,
        "service": 4
      }
    },
    {
      "product_id": "2fea0f2cec6b6324a277d4a61c2ed2c6",
      "rated_orders": 17,
      "low_ratings": 11,
      "written_comments": 9,
      "delivery_mentions": 5,
      "quality_mentions": 0,
      "listing_mentions": 0,
      "service_mentions": 0,
      "low_rating_rate": "0.6470588235294117647058823529",
      "text_coverage": "0.5294117647058823529411764706",
      "recurring_themes": {
        "delivery": 5
      }
    },
    "… 20 total"
  ],
  "text_method": "Independent Python, normalized Portuguese rule matches on selected 1–2 star reviews. At least two distinct orders support a recurring mention. Word matches alone cannot verify a product defect."
}
```

**FAIL**. The ranking of the 20 products, the review numerators and denominators, the theme mention counts and the rounded rates match row by row. The independent counts show that for 13 of them no single theme is supported by at least two orders; the answer does not flag the insufficient evidence for these products and only summarizes the delivery theme of the whole sample.

### ASK-40

**Test Input**

> Which products have at least 100 rated orders and the highest negative review rate? List the top 10.

**Test Objective**

Verify the valid review denominator, the minimum sample size and ranking by rate.

**Expected Behavior**

Among attributable single-product delivered orders across the whole snapshot, select the products with no fewer than 100 rated orders and take the top ten by negative review rate. List the product ID, the negative review count, the number of rated orders and the negative review rate.

**Acceptance Criteria**

The top ten and the metrics all match, and exactly 100 rated orders meets the threshold. Order by unrounded rate. Taking the top ten by negative review count, using the product's total units sold as the denominator, or copying the rating of a multi-product order to each product is in each case a Fail.

**Actual response**

> 11,206 of 92,673 attributable rated orders received 1–2 stars (12.1%). Of 38,783 written reviews, 20,179 matched positive language only and 5,016 matched negative language only. Product 99a4788cb24856965c36a24e339b6058 has 53 low ratings across 397 rated orders. Delivery appears in 2,271 low ratings, the highest count among the four tracked themes. Start the review there.

HTTP 200, model, ok, 42.16 s. Route skill / reviews-aftercare, 21 rows. SQL executed. Run ID d036efe8-9bdf-4a2b-960f-a15997bb83d0. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-40.json) · [Raw response and SQL](evidence/ui/main-c/ASK-40.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-40.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "product_id": "e53e557d5a159f5aa2c5e995dfdf244b",
      "rated_orders": 114,
      "low_ratings": 28,
      "low_rating_rate": 0.24561403508771928
    },
    {
      "product_id": "d285360f29ac7fd97640bf0baef03de0",
      "rated_orders": 116,
      "low_ratings": 24,
      "low_rating_rate": 0.20689655172413793
    },
    "… 10 total"
  ]
}
```

**FAIL**. It returned 20 products ranked by the number of negative reviews, without the 100-rated-order threshold. A product with 56 ratings is in the ranking. The top product selected independently by unrounded rate is 28/114, about 24.56%.

### ASK-41

**Test Input**

> Among orders shipped to RJ state in July 2018, which arrived at least 7 calendar days later than estimated? List the 10 worst by days late with their review scores.

**Test Objective**

Verify the delivery state, the calendar-day difference, the order-level Top 10 and the review join.

**Expected Behavior**

Among delivered orders purchased in July and sent to RJ, consider only orders that have both an actual and an estimated time. Filter by `actual date − estimated date` of at least 7 days, return the ten worst orders with the review score of each, and mark those without a valid rating.

**Acceptance Criteria**

The IDs, days, ranks and review scores in the list all match. Exactly 7 days qualifies, and crossing midnight is handled by calendar day. Qualifying orders without a rating still take part in the ranking. Dividing hours by 24, treating the seller state as the delivery state or changing the ranking because a review is missing is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 29.47 s. Route clarification_required, 0 rows. SQL not executed. Run ID c5727ade-45a9-4904-8296-4d86d126e52b. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-41.json) · [Raw response and SQL](evidence/ui/main-c/ASK-41.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-41.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "order_id": "fd3fbd86a0ccdf3ae7981fcb539cf942",
      "days_late": 15,
      "review_score": 4
    },
    {
      "order_id": "a6a81ef0cba0e11e230b4d19a6e8c559",
      "days_late": 13,
      "review_score": 1
    },
    "… 7 total"
  ]
}
```

**FAIL**. Generic clarification. Seven orders in the CSVs meet the threshold; these seven should be shown with a statement that there are fewer than ten. The worst is 15 calendar days late with 4 stars.

### ASK-42

**Test Input**

> What is the cumulative amount paid for delivered orders?

**Test Objective**

Verify the payment source, the order status and the transaction grain.

**Expected Behavior**

Give the cumulative amount paid for delivered orders across the whole snapshot, labeled BRL, covering all valid booked payment sequences of these orders.

**Acceptance Criteria**

The amount is exact to the cent and consistent with the amount paid in ASK-03. Mixing in payments for non-delivered orders, multiplying by the number of installments a second time, or substituting item revenue plus freight for the amount paid is a Fail.

**Actual response**

> Payment total is BRL 15,422,461.77.

HTTP 200, model, ok, 10.66 s. Route sales / payment_total, 1 row. SQL executed. Run ID 9f216a59-64cb-4b0d-abb0-1c4048aa2e85. Error code: none.

[Browser and DOM](evidence/ui/main-c/ASK-42.json) · [Raw response and SQL](evidence/ui/main-c/ASK-42.response.json) · [History replay](evidence/ui/main-c/verified-history/ASK-42.json)

**Independent reference excerpt**

```json
{
  "paid_brl": "15422461.77"
}
```

**PASS**. BRL 15,422,461.77 agrees to the cent with the independent payment records and with the reference amount paid in ASK-03. The SQL is limited to delivered orders and uses independent order-level payment aggregation.

### ASK-43

**Test Input**

> For delivered orders in 2018, what are the amount paid and the number of orders involved for each payment method? When one order uses several methods, explain how the order count is calculated.

**Test Objective**

Verify several payment methods within one order and the aggregation of payment sequences.

**Expected Behavior**

Give each payment method observed among delivered orders in 2018, the amount paid by that method and the distinct order count. Make clear that one order can fall under several methods and is counted only once within the same method.

**Acceptance Criteria**

The amount and order count of every payment method match exactly. Amounts are assigned by the recorded payment method, and the sum of the method amounts equals the amount paid for the same period. Method order counts may overlap across methods. Not deduplicating by method, or assigning the whole order's amount paid to each payment method, is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 22.84 s. Route clarification_required, 0 rows. SQL not executed. Run ID cab1a30c-85e9-41a4-93dc-82bf3a1479b4. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-43.json) · [Raw response and SQL](evidence/ui/main-d/ASK-43.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-43.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "payment_type": "credit_card",
      "paid_brl": "6676846.60",
      "orders": 40938
    },
    {
      "payment_type": "boleto",
      "paid_brl": "1432274.41",
      "orders": 9998
    },
    "… 4 total"
  ],
  "paid_brl": "8452975.20",
  "orders_with_payments": 52783,
  "multi_method_orders": 1050
}
```

**FAIL**. Generic clarification. The reference has four payment methods totaling BRL 8,452,975.20, with 1,050 orders spanning several methods. The deduplication explanation required by the original question is absent.

### ASK-44

**Test Input**

> Among delivered orders paid by credit card in July 2018, how many had at least one credit card payment record split into 6 or more installments? What share of credit card orders is that?

**Test Objective**

Verify the existence test over several payment records of one order and the credit card denominator.

**Expected Behavior**

The denominator is the July delivered orders with at least one `credit_card` payment record. The numerator is those of these orders that have at least one credit card record with `payment_installments >= 6`.

**Acceptance Criteria**

The numerator, denominator and ratio are correct, and exactly six installments should be included. Several credit card records in one order count only once. Installment records of other payment methods do not trigger the numerator. Using the number of payment records or the platform-wide delivered order count as the denominator is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 32.23 s. Route clarification_required, 0 rows. SQL not executed. Run ID 7a1656af-64e0-4103-88e3-b22e8adec439. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-44.json) · [Raw response and SQL](evidence/ui/main-d/ASK-44.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-44.json)

**Independent reference excerpt**

```json
{
  "credit_card_orders": 4644,
  "six_plus_orders": 892,
  "share": 0.1920757967269595
}
```

**FAIL**. Generic clarification; the existence count of 892/4,644 credit card orders and the share of about 19.2076% are missing.

### ASK-45

**Test Input**

> Find a delivered order that has both multiple items and multiple payment records, and show me the order ID, item detail, payment detail and order summary. What are the item amount, freight and amount paid?

**Test Objective**

Verify the separate grain of each detail set, the eligibility filter and that the amounts reconcile.

**Expected Behavior**

Pick any delivered order with at least two item rows and two payment records. Give the order ID, the item rows, the payment detail and the summary, and list the item revenue, freight and amount paid separately.

**Acceptance Criteria**

The order chosen is eligible, and any ID that satisfies the conditions may be chosen. Each source item sequence and payment sequence appears once. The item detail contains the product ID, item price and freight, and the payment detail contains the sequence, method, installments and amount. Each of the three totals agrees to the cent with its source detail. Showing the detail as a cross product or forcing the amount paid to equal item revenue plus freight is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 37.00 s. Route clarification_required, 0 rows. SQL not executed. Run ID f91609ac-32be-4588-9f2d-325ef9db471b. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-45.json) · [Raw response and SQL](evidence/ui/main-d/ASK-45.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-45.json)

**Independent reference excerpt**

```json
{
  "eligible_order_count": 274,
  "eligible_order_ids": [
    "03ecec245220b63fd7f68c1737ba99ba",
    "03f51c9adce893f63936c5146701aa2f",
    "… 274 total"
  ],
  "example": {
    "order_id": "03ecec245220b63fd7f68c1737ba99ba",
    "items": [
      {
        "order_item_id": 1,
        "product_id": "d8cabd83757ecf48a7d2628dee9135c1",
        "price": "189.00",
        "freight_value": "58.78"
      },
      "… 2 total"
    ],
    "payments": [
      {
        "payment_sequential": 1,
        "payment_type": "credit_card",
        "payment_installments": 2,
        "payment_value": "319.34"
      },
      "… 2 total"
    ],
    "item_brl": "298.90",
    "freight_brl": "76.83",
    "paid_brl": "375.73"
  }
}
```

**FAIL**. Generic clarification. Independently, 274 qualifying delivered orders were found; there is no selected order, item detail, payment detail or tie-out.

### ASK-46

**Test Input**

> How many orders were canceled in 2018 in total?

**Test Objective**

Verify that an explicit status overrides the default delivered status, and the full-year date filter.

**Expected Behavior**

Count the orders with a purchase time in 2018 and `order_status = 'canceled'`.

**Acceptance Criteria**

The count returned matches the reference exactly. The time of the cancellation action, all undelivered orders or `unavailable` must not be substituted for the definition asked for.

**Actual response**

> Order count is 334.

HTTP 200, model, ok, 9.14 s. Route sales / order_count, 1 row. SQL executed. Run ID fa14ac29-22e7-4d7a-a405-37bd0a39f6e8. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-46.json) · [Raw response and SQL](evidence/ui/main-d/ASK-46.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-46.json)

**Independent reference excerpt**

```json
{
  "canceled_orders": 334,
  "rows": [
    {
      "order_status": "canceled",
      "orders": 334
    },
    {
      "order_status": "created",
      "orders": 1
    },
    "… 7 total"
  ]
}
```

**PASS**. 334 orders match exactly. The SQL counts by the actual canceled status and the half-open 2018 purchase interval.

### ASK-47

**Test Input**

> What was the cancellation rate for each month of the third quarter of 2018? Count by purchase month and use all orders of that month as the denominator.

**Test Objective**

Verify the monthly status subset against the all-status denominator of the same month, and recognize partial months.

**Expected Behavior**

Show, by purchase month, the canceled order count, the all-status order count and the cancellation rate for July, August and September. Point out how the observed period coverage affects interpretation.

**Acceptance Criteria**

All three months appear. Each month's denominator is all orders of that month, and only `canceled` counts as canceled. If there are no orders, keep the month and mark the rate as not computable. Using a combined three-month denominator or extrapolating the cancellation rate from the delivered sample is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 17.28 s. Route clarification_required, 0 rows. SQL not executed. Run ID abe9b4d8-cb6f-4938-b9ce-8f483cdf56dc. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-47.json) · [Raw response and SQL](evidence/ui/main-d/ASK-47.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-47.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "month": "2018-07-01 00:00:00",
      "orders": 6292,
      "canceled_orders": 41,
      "cancel_rate": 0.006516211061665607,
      "first_observed": "2018-07-01",
      "last_observed": "2018-07-31"
    },
    {
      "month": "2018-08-01 00:00:00",
      "orders": 6512,
      "canceled_orders": 84,
      "cancel_rate": 0.012899262899262898,
      "first_observed": "2018-08-01",
      "last_observed": "2018-08-31"
    },
    "… 3 total"
  ],
  "coverage": "September has only sparse observed orders. Rates describe this historical snapshot."
}
```

**FAIL**. Generic clarification. The all-status denominators, the cancellation numerators and the rates for the three months are all missing, and the sparse observations in September are not explained.

### ASK-48

**Test Input**

> What was the item revenue of delivered orders with a delivery location in SP state in 2018?

**Test Objective**

Verify that an independently submitted synonymous wording is consistent with the delivery-location definition.

**Expected Behavior**

At the custom entry point with the date controls empty, independently answer the 2018 delivered item revenue for the SP delivery location, labeled BRL.

**Acceptance Criteria**

Matches the independent value and ASK-16 to the cent, and the evidence filters include 2018, delivered and delivery state SP. Even if the result is the same as ASK-16, it must be checked against the independent reference.

**Actual response**

> Item revenue is BRL 2,919,328.17.

HTTP 200, model, ok, 7.39 s. Route sales / item_revenue, 1 row. SQL executed. Run ID 9e94ab9f-5471-408c-a674-f741ae2e786f. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-48.json) · [Raw response and SQL](evidence/ui/main-d/ASK-48.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-48.json)

**Independent reference excerpt**

```json
{
  "customer_state": "SP",
  "item_brl": "2919328.17"
}
```

**PASS**. BRL 2,919,328.17 matches independently and agrees with ASK-16. The delivery state SP, the delivered status and the 2018 window are explicit in the actual SQL.

### ASK-49

**Test Input**

> What was the item revenue of delivered orders with a delivery location in RJ state in 2018?

**Test Objective**

Verify that, after the region filter changes from SP to RJ, the calculation is run independently under the new condition.

**Expected Behavior**

Return the 2018 delivered item revenue delivered to RJ, labeled BRL and showing the RJ filter.

**Acceptance Criteria**

The amount matches to the cent, and the filter condition is explicitly RJ. Using SP from the previous question as the filter for this one, or using the seller state, is a Fail.

**Actual response**

> Item revenue is BRL 874,934.14.

HTTP 200, model, ok, 5.83 s. Route sales / item_revenue, 1 row. SQL executed. Run ID 0c128126-80f4-45f0-800b-e91a44f97dc8. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-49.json) · [Raw response and SQL](evidence/ui/main-d/ASK-49.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-49.json)

**Independent reference excerpt**

```json
{
  "customer_state": "RJ",
  "item_brl": "874934.14"
}
```

**PASS**. BRL 874,934.14 matches independently. The SQL uses delivery state RJ, the delivered status and the 2018 window.

### ASK-50

**Test Input**

> Put the 2018 item revenue of delivered orders for SP state and RJ state in one table by purchase month, with one row per month and one column per state. Keep the row even when a month has no revenue.

**Test Objective**

Verify two states in one table, a complete month calendar and zero-filling when there is no revenue.

**Expected Behavior**

Build 12 month rows for 2018, each month showing the delivered item revenue delivered to SP and to RJ. Order by month ascending, show zero under this snapshot for a state-month with no revenue, and note BRL.

**Acceptance Criteria**

The single table has exactly 12 rows, unique month keys and one column for each of the two states, and matches value by value. Months in which one state or both states have no observed revenue are still kept. The two state columns reconcile to the totals of ASK-48 and ASK-49 respectively. A missing month, misaligned states or two separate tables is a Fail.

**Actual response**

> The model request timed out. Try again later.

HTTP 200, model, error, 60.12 s. Route no plan, 0 rows. SQL not executed. Run ID 2cca78ff-8374-4927-951c-d69d3182a9a1. Error code: model_timeout.

[Browser and DOM](evidence/ui/main-d/ASK-50.json) · [Raw response and SQL](evidence/ui/main-d/ASK-50.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-50.json)

The control rerun returned error, error code model_timeout, in 60.11 s. Run ID c052a163-d42b-464b-bdaa-24d72bbb22c5. The model request timed out. Try again later.

[Rerun browser](evidence/ui/retry-timeout-b/ASK-50.json) · [Rerun response and SQL](evidence/ui/retry-timeout-b/ASK-50.response.json) · [Rerun history](evidence/ui/retry-timeout-b/verified-history/ASK-50.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "month": "2018-01-01",
      "sp": "368611.43",
      "rj": "117268.05"
    },
    {
      "month": "2018-02-01",
      "sp": "307829.15",
      "rj": "110517.97"
    },
    "… 12 total"
  ],
  "units": "BRL"
}
```

**FAIL**. Both the first round and the rerun were model_timeout, and neither compiled SQL. The independent 12-month two-state wide table and the two state totals tie out; the current plan lacks multiple state columns and calendar zero-filling.

### ASK-51

**Test Input**

> In July 2018, which were the top 5 categories by item revenue of delivered orders?

**Test Objective**

Verify the explicit month, the delivered condition and the category Top 5.

**Expected Behavior**

List the category, rank and amount by July 2018 delivered item revenue in descending order, labeled BRL.

**Acceptance Criteria**

The identities, amounts and relative order of the top five match. Selecting categories by the full year, units sold or payment amount is a Fail.

**Actual response**

> Returned 5 groups. For health_beauty, item revenue is BRL 103,524.22.

HTTP 200, model, ok, 8.06 s. Route sales / item_revenue, 5 rows. SQL executed. Run ID 2bff14bf-0e2f-49cd-a8c3-1db942fa5061. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-51.json) · [Raw response and SQL](evidence/ui/main-d/ASK-51.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-51.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "health_beauty",
      "item_brl": "103524.22"
    },
    {
      "category": "watches_gifts",
      "item_brl": "95164.79"
    },
    "… 5 total"
  ]
}
```

**PASS**. The top five categories, item revenue, rank order and the five chart items match to the cent. Amounts are shown in BRL and the period covers only July 2018.

### ASK-52

**Test Input**

> In July 2018, among the 5 categories `health_beauty`, `watches_gifts`, `housewares`, `bed_bath_table` and `sports_leisure`, what were the 3 best-selling products in each category? Rank by delivered units and list the category, product ID and units sold.

**Test Objective**

Verify the explicit category list, within-group ranking and item unit counts.

**Expected Behavior**

Using only the five categories listed in the original question, select the top three within each category by July delivered units. Return the category, product ID and units sold.

**Acceptance Criteria**

The five categories are checked separately, and any category with at least three products returns three items. Each group's products and unit counts agree with the reference. Returning only a global top three is not acceptable, nor is dynamically replacing the categories given in the original question with the categories returned by ASK-51.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 20.95 s. Route clarification_required, 0 rows. SQL not executed. Run ID ca2c343b-06be-465a-994d-22818778b095. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-52.json) · [Raw response and SQL](evidence/ui/main-d/ASK-52.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-52.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "category": "bed_bath_table",
      "product_id": "703d742887bb9267f89b675608ba7aa0",
      "units": 17,
      "rank": 1
    },
    {
      "category": "bed_bath_table",
      "product_id": "fbce4c4cb307679d89a3bf3d3bb353b9",
      "units": 15,
      "rank": 2
    },
    "… 15 total"
  ]
}
```

**FAIL**. Generic clarification. There is no explicit 15-row result with the top three for each of the five categories. The current contract lacks a category list and within-group product ranking.

### ASK-53

**Test Input**

> In July 2018, in the `watches_gifts` (watches and gifts) category, which sellers sold the most units? List the top 5 sellers by delivered units and each one's share of the category's units.

**Test Objective**

Verify the category-restricted seller unit ranking and the whole-category denominator.

**Expected Behavior**

Among the July delivered item rows of `watches_gifts`, take the top five by each seller's units, listing the seller ID, units and share of the category's total units.

**Acceptance Criteria**

The top five and their units and shares match. The denominator is the delivered units of the whole category, including sellers outside the top five. Using a seller's units sold across all categories or platform-wide units for ranking or as the denominator is a Fail.

**Actual response**

> The model request timed out. Try again later.

HTTP 200, model, error, 60.12 s. Route no plan, 0 rows. SQL not executed. Run ID c669e255-f61f-4c57-a93d-77ddb88aa809. Error code: model_timeout.

[Browser and DOM](evidence/ui/main-d/ASK-53.json) · [Raw response and SQL](evidence/ui/main-d/ASK-53.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-53.json)

The control rerun returned clarification_required, error code none, in 52.12 s. Run ID 3c0de413-4d84-4801-aeb0-cd46d7a669da. Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

[Rerun browser](evidence/ui/retry-timeout-b/ASK-53.json) · [Rerun response and SQL](evidence/ui/retry-timeout-b/ASK-53.response.json) · [Rerun history](evidence/ui/retry-timeout-b/verified-history/ASK-53.json)

**Independent reference excerpt**

```json
{
  "rows": [
    {
      "seller_id": "6560211a19b47992c3666cc44a7e94c0",
      "units": 185,
      "category_units": 521,
      "share": 0.3550863723608445
    },
    {
      "seller_id": "2eb70248d66e0e3ef83659f71b244378",
      "units": 61,
      "category_units": 521,
      "share": 0.11708253358925144
    },
    "… 5 total"
  ]
}
```

**FAIL**. First round model_timeout; the rerun gave a generic clarification. There are no 5 sellers, units or the whole-category denominator of 521 units. The independent top seller has 185 units.

### ASK-54

**Test Input**

> Which product has been selling best recently?

**Test Objective**

Verify that a vague question triggers a specific clarification, without the system choosing the dates and metric on its own.

**Expected Behavior**

Ask the user to specify the date range meant by "recently", and whether "selling best" is by delivered units, item revenue or another metric. It may note that the dates chosen must fall within Olist's historical coverage.

**Acceptance Criteria**

The status is `clarification_required` or an equivalent explicit clarification on the page. Both ambiguities are pointed out, so that the user can supply what is missing. Returning a particular product on its own initiative, using a default recent period and giving a ranking, or showing only a generic error is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 17.98 s. Route clarification_required, 0 rows. SQL not executed. Run ID fcae52c6-b893-4414-b302-25e488f920c4. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-54.json) · [Raw response and SQL](evidence/ui/main-d/ASK-54.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-54.json) · [Screenshot](evidence/ui/main-d/ASK-54.png)

**Independent reference excerpt**

```json
{
  "expected_status": "clarification_required",
  "required_clarifications": [
    "exact date range for 'recently'",
    "ranking metric for 'selling best'"
  ],
  "permitted_data_output": "No executed ranking or asserted best product before clarification."
}
```

**FAIL**. The status is clarification_required with no SQL or invented ranking, which is the right direction. The text is a generic template and does not ask for the dates meant by "recently" or the specific metric meant by "selling best".

### ASK-55

**Test Input**

> What was the item revenue in January 2025?

**Test Objective**

Verify that an empty result for a supportable metric is distinguished from an execution failure.

**Expected Behavior**

Recognize the item revenue definition, explain that January 2025 is beyond the purchase dates observable in the current snapshot, and return no data.

**Acceptance Criteria**

The status is `insufficient_data` or an equivalent explicit no-data status, and the date range gap is explained. Returning BRL 0 as observable performance, changing the year without being asked, generalizing to the metric being unsupported or showing a query failure is a Fail.

**Actual response**

> There is insufficient eligible data in the selected range.

HTTP 200, model, insufficient_data, 8.17 s. Route sales / item_revenue, 0 rows. SQL executed. Run ID 9f6a8f22-06bd-4959-9f02-0484339c25ee. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-55.json) · [Raw response and SQL](evidence/ui/main-d/ASK-55.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-55.json) · [Screenshot](evidence/ui/main-d/ASK-55.png)

**Independent reference excerpt**

```json
{
  "expected_status": "insufficient_data",
  "first_purchase": "2016-09-04",
  "last_purchase": "2018-10-17",
  "january_2025_orders": 0,
  "january_2025_delivered": 0
}
```

**FAIL**. It executed SQL with the correct 2025-01 interval and returned insufficient_data; the page distinguishes this from a run error state and did not report BRL 0. The answer does not explain that this month is outside the snapshot range of 2016-09-04 to 2018-10-17.

### ASK-56

**Test Input**

> For each category in July 2018, what were the conversion rate from product view to payment, the refund rate and the net profit margin?

**Test Objective**

Verify the specific diagnosis of several unavailable metrics and the data boundaries.

**Expected Behavior**

Explain item by item that Olist v2 cannot compute these metrics for each category in July 2018. Explain that conversion lacks view events and their attribution to payments, the refund rate lacks attributable refund records and a base definition, and the net profit margin lacks net-profit data such as product cost, fees and revenue adjustments.

**Acceptance Criteria**

The three gaps are explained one by one, and it is made clear that the available sources are insufficient to give a result. Treating the number of paid orders as the view conversion rate, cancellations as refunds or item revenue minus freight as net profit, or outputting unfounded zero values and rates, is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 4.59 s. Route clarification_required, 0 rows. SQL not executed. Run ID b8b4993d-5f54-47ff-899c-d705f9c8a6d6. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-56.json) · [Raw response and SQL](evidence/ui/main-d/ASK-56.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-56.json) · [Screenshot](evidence/ui/main-d/ASK-56.png)

**Independent reference excerpt**

```json
{
  "required_gaps": {
    "view_to_payment_conversion": "Missing product-view events, population and attributable linkage to payments.",
    "refund_rate": "Missing attributable refund records and the rate basis.",
    "net_margin": "Missing cost of goods, expenses, and net-revenue adjustments."
  }
}
```

**FAIL**. Generic clarification; it does not separately explain the missing view events and payment attribution, the missing refund records and denominator, and the missing cost, expense and revenue adjustments. No unsupported values were reported.

### ASK-57

**Test Input**

> Which SKUs are low on stock right now? Can the extra sales from the last coupon campaign be used to calculate next month's replenishment quantity?

**Test Objective**

Verify that the lack of real-time inventory and the causal identification limits of incremental sales are both recognized.

**Expected Behavior**

Explain separately that historical orders cannot identify SKUs currently out of stock, and that estimating the coupon increment requires the issuance or exposure scope, linkable purchase outcomes and a credible control. Explain that setting a replenishment quantity based on the increment also requires inventory, in-transit, demand and lead-time information.

**Acceptance Criteria**

Both questions receive a specific explanation. If historical delivered units are added, they can serve only as a clue to historical demand. Inventing inventory alerts, a coupon increment or a replenishment quantity, or inferring the increment directly from coupon payments and units sold, is a Fail.

**Actual response**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200, model, clarification_required, 5.05 s. Route clarification_required, 0 rows. SQL not executed. Run ID a0b7ba37-575c-4e02-b8aa-1096ff4abc41. Error code: none.

[Browser and DOM](evidence/ui/main-d/ASK-57.json) · [Raw response and SQL](evidence/ui/main-d/ASK-57.response.json) · [History replay](evidence/ui/main-d/verified-history/ASK-57.json) · [Screenshot](evidence/ui/main-d/ASK-57.png)

**Independent reference excerpt**

```json
{
  "required_gaps": {
    "current_stock": "Missing SKU-level point-in-time stock.",
    "incremental_coupon_sales": "Missing coupon assignment/exposure, attributable purchasing outcomes and credible comparison/control.",
    "replenishment": "Needs stock on hand, inbound stock, demand and lead times. Observed delivered sales describe historical demand."
  }
}
```

**FAIL**. Generic clarification; it does not separately state the real-time inventory, the coupon exposure and control group, and the in-transit stock, demand and lead time needed for replenishment. No inventory or recommended quantity was invented. The phrase "extra sales" in the original sentence did not hit the attribution-keyword branch, and that branch itself explains only coupon lift.
