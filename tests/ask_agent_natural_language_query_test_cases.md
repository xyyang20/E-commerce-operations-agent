# Ask the agent Natural-Language Query Test Cases

**Review draft · Olist v2 · 57 independent test cases · Pending execution**

This checklist is used to review the business definitions, results and evidence after a natural-language question is submitted from **Ask the agent → Custom question**. Each case keeps the original input and gives an acceptance method that can be re-checked independently. Cases marked **Needs Clarification** list the definitions still to be confirmed and the criteria that can already be reviewed.

- Sources for the test inputs and functional requirements. [Original question list](ask_agent_natural_language_query_tests.md) · [PRD](../docs/PRD.md) · [Acceptance plan](../docs/acceptance.md)
- Sources for the business definitions and data boundaries. [Data dictionary](../docs/data-dictionary.md) · [Operations analysis methods](../docs/operations-methods.md) · [Merchant scoring and review attribution](../docs/merchant-scoring.md) · [Analysis skills requirements](../docs/design/specs/2026-11-20-analysis-skills.md)
- The implementation scope checked covers the custom entry point, the API and controller, the model plan, the warehouse views and each specialized analysis. [Ask page](../frontend/src/Ask.tsx) · [API](../commerce/api.py) · [Controller](../commerce/agent.py) · [Plans and compilation](../commerce/plans.py) · [Model routing](../commerce/model.py) · [Warehouse definition](../commerce/schema.py) · [Statistics](../commerce/stats.py) · [Operations skills](../commerce/operations_skills.py) · [Fulfillment skills](../commerce/skills.py) · [Review skills](../commerce/review_skills.py)

## Settings for execution after review

- Use the Olist v2 snapshot that corresponds to `runtime/olist-v2`. Record the current snapshot ID, data range and model mode, and verify the snapshot's origin against the hashes of the original CSVs. To test the regular product path, use the workbench with the configured model. Leave the date controls empty, select Custom question, and submit the original text of each question one at a time. The workbench's default answer language is English, and this checklist verifies the business semantics of Chinese input.
- **Pass** requires meeting both the criteria stated for that case and the applicable common criteria. **Fail** covers wrong values, wrong definitions, missing fields or missing groups, and fabricated evidence. For a question whose definition is settled and whose source data is sufficient, a generic clarification, an execution failure or completing only part of the task also counts as Fail. **Needs Clarification** defers only the formal verdict that depends on an open definition, and the conditions that are already settled can still be checked.
- The typed plan on the custom path restricts the metrics, dimensions and skills, offline grammar matching is limited, and skills have fixed inputs and outputs. The formal verdict is based on the result of the original question at the custom entry point, and the actual route and any missing items are recorded. Results obtained by choosing a skill button, passing dates by hand or rewording the question may be used to locate problems.
- A successful analysis should allow the request ID, original question, status, snapshot, metric definitions, filters, grain, actual read-only SQL, results and applicable limitations to be retrieved from the run record. Grouped sales queries that the PRD requires to be supported provide a chart consistent with the table. Questions that explicitly ask for a plot are accepted against the per-case chart standard. Clarifications and refusals should explain the corresponding gap. If no query was run, the evidence must not contain fabricated executed SQL. Empty results and execution errors must be distinguishable on the page and in the run status. [FR-01 to FR-03](../docs/PRD.md)
- Compare keys, counts, amounts and order row by row. Counts and IDs must match exactly, amounts are computed in decimal to the cent, averages, ratios and intervals are checked at the raw precision at which the results can be exported, and the page display is rounded to the corresponding unit and decimal places. Intermediate calculations and rankings use unrounded values, and metrics for which the documentation explicitly requires rounding first follow the corresponding rule. Where a ranking has an established tie rule, check against that rule. For other Top N lists, if there is a tie at the cutoff, verify all members that rank above the boundary, and check the boundary members against an explicit and consistent tie rule. A zero denominator is expressed as no data or not computable.
- For open-ended analysis, verify one by one the values, comparison groups and sample sizes cited by the conclusions, and check whether the reasoning is consistent with the evidence used and covers the original question. Comment themes are verified through local aggregation, and public output uses only anonymous IDs and summaries. Writing an observational association as a proven causal relationship is prohibited.

## Independent reference (ground truth) definitions

Use independent DuckDB queries to read the original CSVs or the warehouse base tables, or read the CSVs with the Python standard library and compute amounts with `Decimal`. Reference calculations are rebuilt from the source fields and avoid calling the Agent, the plan compiler, the report views and the skill results. The Agent's evidence SQL is used to trace its own answers. Existing independent references cover some of the basic questions, the review groupings and merchant scoring, and extended calculations are completed as described for each case. [Independent CSV reference](../evaluation/kaggle_olist/oracle.py) · [Independent merchant and product review reference](../evaluation/skill_checks/merchant_oracle.py) · [CSV manifest](../evaluation/kaggle_olist/verified/manifest.json)

Each case uses the following notation to describe the input tables of the reference SQL or Python. Explicit date ranges use the source-local `order_purchase_timestamp`, with the start date inclusive and the end date exclusive. Months are by purchase month. Records with an empty date do not take part in calculations that filter by date or split by month.

| Notation | Constructed independently from the original fields |
|---|---|
| `O` | `orders`, one row per order, keeping every status. Joined to `customers` through `customer_id` to get the delivery state, the raw delivery city and `customer_unique_id`. |
| `D` | Orders in `O` with `order_status = 'delivered'`. Item revenue and units sold with no status specified use this set by default. |
| `I` | `order_items` joined to `D` through `order_id`. One row counts as one unit, `price` is the item revenue, and `freight_value` is reported separately. The category takes, in order, the English translation, the source category, then `unknown`. When grouping by seller or product, attribution is by item row. |
| `P` | `order_payments` joined to `D` through `order_id`. One row corresponds to a unique `(order_id, payment_sequential)`, and the amount paid is taken from `payment_value`. |
| `R` | Valid records with 1–5 stars in `order_reviews`, one selected per order. Ordered by answer time descending, creation time descending (nulls last), review ID ascending (nulls last), then source CSV record number ascending. 1–2 stars is a negative review. Orders without a valid review keep null values after the join. |
| `T` | Orders in `D` whose actual and estimated delivery times are both non-null. Late uses, as the question requires, actual time > estimated time or actual date > estimated date. With calendar days, a delivery later in the day on the estimated date still counts as on-time. |
| `S` / `K` | Unique attribution is determined from all item rows of an order. When every row points to the same non-null seller that can be found in the seller master table, the order belongs to `S`. Likewise, when every row points to the same identifiable product, the order belongs to `K`. Each order is counted only once. |

The base SQL below can serve as a reference for order-level aggregation. When computing order-level metrics by month, state or buyer, attach the dimension on the `orders` side. Grouping by product, seller, payment method or review uses the grain of each case.

```sql
WITH items_per_order AS (
    SELECT order_id, SUM(price) AS item_brl, SUM(freight_value) AS freight_brl
    FROM order_items
    GROUP BY order_id
), payments_per_order AS (
    SELECT order_id, SUM(payment_value) AS paid_brl
    FROM order_payments
    GROUP BY order_id
)
SELECT COUNT(*) AS delivered_orders,
       SUM(COALESCE(i.item_brl, 0)) AS item_brl,
       SUM(COALESCE(i.freight_brl, 0)) AS freight_brl,
       SUM(COALESCE(p.paid_brl, 0)) AS paid_brl,
       SUM(COALESCE(i.item_brl, 0)) / NULLIF(COUNT(*), 0) AS aov_brl
FROM orders AS o
LEFT JOIN items_per_order AS i USING (order_id)
LEFT JOIN payments_per_order AS p USING (order_id)
WHERE o.order_status = 'delivered'
HAVING COUNT(*) > 0
```

When verifying review-related questions, generate `R` from the original review records with an independent query. If reading the CSV directly, `source_row` is numbered from 1 after CSV parsing, and a quoted field that contains a line break is still a single record.

```sql
SELECT order_id, review_id, review_score, review_comment_title, review_comment_message
FROM order_reviews
WHERE review_score BETWEEN 1 AND 5
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY review_answer_timestamp DESC NULLS LAST,
             review_creation_date DESC NULLS LAST,
             review_id ASC NULLS LAST,
             source_row ASC
) = 1
```

## Open definitions

| Case | Acceptance definition to be confirmed |
|---|---|
| ASK-12 | The fixed number of places in the decline ranking, and whether the question accepts listing only the most severe segment. |
| ASK-15 | Delivery outcomes known as of the end of July, or May–July assigned to months by purchase date with delivered units reviewed retrospectively by final status. |
| ASK-27 | The order attribution for seller service performance, and whether the platform benchmark uses the same definition as the single-seller sample. |
| ASK-30 | The fixed number of places in the product increment ranking, and whether the question accepts listing only the segment with the largest contributions. |
| ASK-38 | Whether delivery duration is the actual elapsed time or compares dates only, and the quantile algorithm used for P90. |

## 1. Platform sales and business trends

### ASK-01 All, delivered and canceled orders

**Test Input**

> How many orders does the platform have in total? How many of them were delivered and how many were canceled?

**Test Objective**

Understand the platform-wide order total and two explicit status subsets at the same time.

**Expected Behavior**

Across the whole snapshot, count separately all orders, orders with status delivered and orders with status canceled.

**Acceptance Criteria**

The three counts each match, and the total includes the remaining statuses. Treating the sum of delivered and canceled as the total, or merging unavailable into canceled, is a Fail.

**Ground Truth / Validation Method**

Independent SQL aggregates `COUNT(*)`, `COUNT(*) FILTER (WHERE order_status = 'delivered')` and `COUNT(*) FILTER (WHERE order_status = 'canceled')` on `orders` at the same time. Also group by status to check that the full total reconciles.

### ASK-02 Platform-wide item revenue

**Test Input**

> What is the total item revenue?

**Test Objective**

Recognize the item revenue definition when no status is explicitly specified.

**Expected Behavior**

Give the sum of the prices of delivered item rows across the whole snapshot, noting BRL, the delivered scope and the definition that reports freight separately.

**Acceptance Criteria**

Return a single item revenue figure that matches the independent amount to the cent. Mixing in undelivered prices, freight or payment amounts is a Fail.

**Ground Truth / Validation Method**

SQL runs `SUM(price)` on `I`, or recompute with `Reference.revenue` from the independent CSV reference.

### ASK-03 Item revenue, freight and amount paid

**Test Input**

> For delivered orders, what are the item revenue, the freight and the amount paid? Report all three in Brazilian reais.

**Test Objective**

Test a multi-metric result and the different data grains of items and payments.

**Expected Behavior**

On the same set of delivered orders, give the item revenue, freight and amount paid separately, all three labeled BRL.

**Acceptance Criteria**

The three figures each match. An order with multiple items and multiple payments contributes each of its own source detail rows only once to each figure. Substituting item revenue plus freight directly for the amount paid, or multiplying the number of installments into the payment amount, is a Fail.

**Ground Truth / Validation Method**

Use the common base SQL to pre-aggregate items and payments independently. In addition, for delivered orders with two or more item rows and two or more payment rows, recompute the three amounts per order from the CSVs to check for many-to-many inflation.

### ASK-04 Platform-wide delivered average order value (AOV)

**Test Input**

> What is the average order value for delivered orders across the platform?

**Test Objective**

Verify the order grain and the numerator and denominator of average order value.

**Expected Behavior**

Give the BRL-per-order result of delivered item revenue divided by the delivered order count across the whole snapshot, and state the two inputs.

**Acceptance Criteria**

The average order value and the numerator and denominator used to explain it all match. A multi-item order is counted only once, and a delivered order with no item rows still belongs in the order denominator. Wrongly using the payment amount or the item unit count is a Fail.

**Ground Truth / Validation Method**

Run the reference calculation of the common base SQL and cross-check with `Reference.revenue / len(Reference.delivered)` from the independent CSV.

### ASK-05 Monthly delivered orders in 2017

**Test Input**

> How many delivered orders were there in each month of 2017?

**Test Objective**

Verify the full calendar year, grouping by purchase month and chronological ordering.

**Expected Behavior**

Return the delivered order count for each month from January to December 2017, in ascending month order.

**Acceptance Criteria**

Each of the 12 calendar months appears once, the counts match the reference, and the total equals the delivered order count for the whole of 2017. Using the delivery month or mixing in 2018 is a Fail.

**Ground Truth / Validation Method**

Filter `D` by `[2017-01-01, 2018-01-01)` and count orders by `DATE_TRUNC('month', order_purchase_timestamp)`. Check coverage against a 12-month calendar, then compare with `Reference.month_counts`.

### ASK-06 Three-metric trend, January–July 2018

**Test Input**

> From January to July 2018, what were the monthly item revenue, delivered order count and average order value? Plot the trend by month.

**Test Objective**

Verify a multi-metric monthly table and trend visualization over the same time window.

**Expected Behavior**

Give item revenue, delivered order count and average order value by purchase month, presented as a multi-series chart with a shared month axis or as aligned sub-charts. Label BRL, orders and BRL per order.

**Acceptance Criteria**

The table has exactly 7 months, and the three columns match month by month. The trend chart covers all three metrics and all months, its points agree with the table, and the different units are distinguishable. Leaving a metric off the chart, misaligning months or treating a multi-month average order value as a single-month average order value is a Fail.

**Ground Truth / Validation Method**

Assign `D` to months over `[2018-01-01, 2018-08-01)`, aggregate `I.price` independently and then join by order. Recompute average order value as each month's item revenue ÷ the same month's order count. Check the series on the chart against the reference long table `(month, metric, value)`.

### ASK-07 First-quarter item revenue, year over year

**Test Input**

> How much did item revenue in the first quarter of 2018 grow compared with the same period in 2017? Show me both period amounts, the increase and the growth rate.

**Test Objective**

Verify the same period across years, the difference and the base period of the growth rate.

**Expected Behavior**

Using delivered item revenue for two complete calendar quarters, give the first-quarter amounts for 2017 and 2018, the 2018 minus 2017 amount and the growth rate.

**Acceptance Criteria**

Both period amounts, the signed difference and `difference / Q1 2017 amount` are all correct. When the base period is zero, the growth rate should be not computable. Using the previous quarter, using 2018 as the denominator or wrongly using the delivery date is a Fail.

**Ground Truth / Validation Method**

Run two independent `SUM(price)` aggregations on `I`, with the windows `[2017-01-01, 2017-04-01)` and `[2018-01-01, 2018-04-01)` respectively. Compute the reference values with Decimal subtraction, division and rounding.

### ASK-08 June-to-July sales growth and category contribution

**Test Input**

> How much more was sold in July 2018 than in June? How did the number of buyers, purchase frequency and average order value each change? Which categories contributed most to the revenue growth?

**Test Objective**

Verify the comparison of business metrics, category increment attribution and completeness of evidence.

**Expected Behavior**

Give item revenue, unique buyers, purchase frequency and average order value for the two months, with signed changes. State that growth contribution is computed as each category's July minus June item revenue, and label declining categories as offsets.

**Acceptance Criteria**

The two-month values and differences of all four metrics match. Buyers are deduplicated by cross-order ID, the frequency numerator is limited to orders from identifiable buyers, and average order value uses all delivered orders. The category with the largest positive contribution and its amount must be correct, and the other contribution items listed should also be consistent with their stated ordering and scope. Calling the largest negative change a growth contribution, ignoring categories with sales in only one month, or presenting correlated changes as a causal decomposition is a Fail.

**Ground Truth / Validation Method**

Independent SQL uses `D` to count orders and identifiable buyers by month and uses `I` to aggregate item revenue by month. Apply a `FULL OUTER JOIN` to the June and July category aggregates, set the amount of a missing month to zero, compute the signed difference and re-check the contribution ordering. The differences across all categories should sum to the platform difference. If the five items with the largest absolute change from the methods document are shown, check them separately by `ABS(difference)`.

## 2. Categories, products and prices

### ASK-09 Top 10 categories by revenue in 2018

**Test Input**

> Ranked by item revenue in 2018, which are the top 10 categories?

**Test Objective**

Verify the calendar year, the category dimension and Top 10 ordering by item revenue.

**Expected Behavior**

Aggregate BRL item revenue by category over delivered item rows in 2018, and list ten categories and their amounts in descending order.

**Acceptance Criteria**

The ten categories, amounts and precedence order match. In a multi-category order, each item amount goes to its own category. Counting the whole-order amount repeatedly in every category, or taking only fully covered months, is a Fail.

**Ground Truth / Validation Method**

Filter `I` to 2018, `GROUP BY category`, `SUM(price)`, and take the top ten by amount descending. The ranking can also be derived independently from `Reference.categories_2018` in the CSV reference.

### ASK-10 Top 10 products by delivered units in July

**Test Input**

> What were the 10 best-selling products in July 2018? Rank by delivered item units and list the product ID, category and units sold.

**Test Objective**

Verify ordering by item-row unit count and the category label.

**Expected Behavior**

Aggregate units by `product_id` over delivered items in July 2018, and return the product ID, category and units sold.

**Acceptance Criteria**

The ten identifiable products and their unit counts match the reference, and each product appears once. Using order count, item revenue or category as the ranking unit is a Fail.

**Ground Truth / Validation Method**

Group July `I` by non-null product ID with `COUNT(*)`, take the top ten descending, join the product and category translation, and verify item by item.

### ASK-11 Categories with more units sold but lower revenue

**Test Input**

> In July 2018, which categories sold more units than in June but had lower revenue? List the units sold, revenue and average realized unit price for each of the two months.

**Test Objective**

Verify a cross-month double condition, zero units sold and average realized unit price.

**Expected Behavior**

Compare June and July category by category, select the categories whose July units strictly increased and whose item revenue strictly decreased, and list units, item revenue and average realized unit price month by month.

**Acceptance Criteria**

The set of matching categories is complete and every field matches. Categories with equal units or equal revenue do not match. Average realized unit price is the item revenue ÷ units of the same category in the same month, and is not computable at zero units. Missing either filter condition is a Fail.

**Ground Truth / Validation Method**

Aggregate `I` by `category × month` for June–July with `COUNT(*)` and `SUM(price)`. After a full outer join of the two months, fill in the units and amount of missing months, filter by the two strict inequalities, and compute average realized unit price through `NULLIF(units, 0)`.

### ASK-12 Categories with declining units and active sellers in July

**Test Input**

> In July 2018, which categories lost the most units compared with June? How many sellers made a sale in each of these categories in July?

**Test Objective**

Verify ordering by negative unit change, categories that disappeared and the distinct seller count.

**Expected Behavior**

Select the categories whose July units are below June's, ordered from the largest to the smallest shortfall in units, and show the units for the two months, the difference and the July distinct seller count.

**Acceptance Criteria**

The settled criteria are that only declining items are included, the items listed agree with a prefix of the complete decline ranking, and each row's difference and July seller count are correct. A declining category with no July sales may have zero sellers. **Needs Clarification** · The fixed number of places, or whether the complete decline ranking may be submitted, needs to be confirmed. The 15-item absolute-change ranking of the existing method contains both increases and decreases.

**Ground Truth / Validation Method**

Conditionally aggregate `COUNT(*)` for the two months by category on `I`, and compute `COUNT(DISTINCT seller_id)` for July independently. Generate all declining items in descending order of `(June units − July units)`, and keep the full set for checking once the truncation rule is confirmed.

### ASK-13 Leading seller with more than half of category revenue

**Test Input**

> In July 2018, in which categories did more than half of the revenue come from a single seller? List the category, the leading seller ID and its share of revenue.

**Test Objective**

Verify two-level aggregation, the within-category ratio and the strict threshold.

**Expected Behavior**

For each July category, find the seller with the highest item revenue, list its seller ID and the ratio of its item revenue to the category's total item revenue, and show only those above one half.

**Acceptance Criteria**

Each matching category appears once, the ratios match the reference, and groups at exactly 50% or with a zero denominator are correctly excluded. The denominator is the whole category's item revenue. Using order volume or platform-wide item revenue as the denominator is a Fail.

**Ground Truth / Validation Method**

Aggregate `SUM(price)` over July `I` by `(category, seller_id)`, and compute the full amount by `category` independently. In each category select the highest identifiable seller, and test `2 × seller amount > category amount` on unrounded amounts.

### ASK-14 Adjacent-month price direction and change in units sold

**Test Input**

> When the average realized unit price of the same product rises or falls between two adjacent months, how do units sold usually change? Group by price increase, price decrease and unchanged price, and give the sample size.

**Test Objective**

Verify same-product pairing, grouping by increase, decrease and unchanged, sample sizes and observational interpretation.

**Expected Behavior**

Apply the price and units sold method, comparing the actual average realized unit price of the same product across comparable adjacent months. Each side has at least three delivered item rows with a positive price. Determine price increase, price decrease or unchanged price from the average price rounded to the cent, and report for each group the number of pairs, the number of distinct products, the median change in units sold, the share of pairs with growth in units sold and the median price change.

**Acceptance Criteria**

Each group's sample and statistics match. A pair represents consecutive calendar months of the same product. The same product can contribute several pairs. The conclusion is stated as an observational relationship and explains the gaps in promotion, inventory, exposure and control data. Pairing across products, treating the truncated first and last months as complete months or claiming that price caused the change in units sold is a Fail.

**Ground Truth / Validation Method**

Use Python to determine the fully covered months from `D`, requiring that the first and last days are covered and that there are orders within the first 7 days and within the last 7 days. For the positive-price rows of `I`, record the count and the Decimal average price by `(product ID, month)`, keeping groups with no fewer than 3 units per month. Match keys of the same product that are one calendar month apart, and compute each group's results by average price direction with independent medians and Boolean counts.

### ASK-15 August replenishment review as seen from the end of July

**Test Input**

> Suppose it is now the end of July 2018. Looking only at delivered units from May to July, which products should go on the August replenishment review list? Show me the units sold in each month.

**Test Objective**

Verify three-month units sold, the historical information boundary, candidate selection and a well-founded next step.

**Expected Behavior**

Present delivered units per product for May, June and July, and identify review candidates using the project's product outlook method. Explain zero units for missing months, consecutive changes and the inventory or supply conditions to be checked for each item.

**Acceptance Criteria**

The settled criteria are that only May–July inputs are used and each candidate's three monthly unit counts match the applicable reference. According to the documentation, at least ten units over the three months, ordered by absolute first-to-last change and July units descending, then by product ID, showing the top 15 items. Recommendations are based on historical units sold and on inventory and lead-time conditions. **Needs Clarification** · Whether the end-of-July perspective excludes orders that were delivered only in August or later. Citing units from August purchases or treating the reference quantity as a definite order quantity is a Fail.

**Ground Truth / Validation Method**

Construct two sets of candidate reference SQL. Both count `I` over `[2018-05-01, 2018-08-01)` by purchase month and product, fill in zeros and select candidates by the conditions above. The strict historical perspective additionally requires the actual delivery time to be non-null and `< 2018-08-01`. Re-check the planning reference quantity shown against the median of the three monthly unit counts, and check item by item whether each recommendation is consistent with the three-month trajectory.

## 3. Regions and buyers

### ASK-16 2018 item revenue by SP delivery location

**Test Input**

> What was the item revenue of delivered orders in São Paulo state (SP) in 2018? Count by delivery location.

**Test Objective**

Verify the delivery region filter, the calendar year and an unambiguous sales total.

**Expected Behavior**

Obtain the delivery state through the order's `customer_id`, and sum the item prices of delivered orders delivered to SP in 2018, labeled BRL.

**Acceptance Criteria**

The amount matches the reference and aligns with ASK-48. Mixing in attributes other than the delivery location, non-delivered orders or freight is a Fail.

**Ground Truth / Validation Method**

Filter 2018 `I` by `customer_state = 'SP'` and run `SUM(price)`. Cross-check using order-level pre-aggregated amounts and the list of SP orders.

### ASK-17 Top five delivery states by delivered orders

**Test Input**

> Which delivery state had the most delivered orders in 2018? Show me the top 5 and each state's share of the platform total.

**Test Objective**

Verify state-level ranking and shares that use the platform-wide denominator.

**Expected Behavior**

Return the five largest delivery states in 2018, giving the state, the order count and each state's share of all delivered orders on the platform, and identify the first place.

**Acceptance Criteria**

The top five and the first place agree with the reference, and each order is counted once. Shares are uniformly divided by the total number of delivered orders on the platform in 2018, including orders outside the top five. The shares of the five states are not required to sum to 100%.

**Ground Truth / Validation Method**

Aggregate `COUNT(*)` over 2018 `D` by `COALESCE(customer_state, 'unknown')`. First obtain the platform-wide count, then take the top five by group count descending and compute the ratios.

### ASK-18 Top five delivery cities by orders in SP state

**Test Input**

> Within SP state in 2018, which delivery cities had the most delivered orders? List the top 5.

**Test Objective**

Verify the combined use of the state and city dimensions, and order deduplication.

**Expected Behavior**

Count delivered orders delivered to SP in 2018 by raw delivery city, and list the top five cities and their order counts.

**Acceptance Criteria**

The top five cities and order counts match. The counts come from SP state orders, separated by city. Substituting the seller city, the state ranking or the number of item rows is a Fail.

**Ground Truth / Validation Method**

Filter 2018 `D.customer_state = 'SP'`, compute `COUNT(*)` by `customer_city` for identifiable cities and take the top five.

### ASK-19 Top five SP categories and their platform rank for the same period

**Test Input**

> Which 5 categories had the highest revenue in SP state in 2018? Where does each rank by platform-wide revenue for the same period?

**Test Objective**

Verify ranking over the full set before mapping, and consistent definitions for the region and the platform.

**Expected Behavior**

Using 2018 delivered item revenue, generate an SP category ranking and a platform-wide category ranking separately, and show for each of the SP top five its rank in both rankings and its SP item revenue.

**Acceptance Criteria**

The SP top five and amounts match, and each category's platform rank comes from the complete platform-wide set of categories. Re-ranking only within the SP top five, using a different period or passing off the within-state rank as the platform rank is a Fail.

**Ground Truth / Validation Method**

Run the 2018 category amount aggregation on `I` separately with and without the state condition. Both rankings form ranks from all categories of the period by amount descending, and the platform rank is then joined to the SP top five by category. If ties actually occur, check against the disclosed rank rule that is consistent across the full ranking.

### ASK-20 Monthly unique and first-time buyers in the first half

**Test Input**

> In the first half of 2018, how many unique buyers did the platform have each month? How many of them were completing their first delivered order in this dataset?

**Test Objective**

Verify cross-order identity deduplication and first-order determination over the full history.

**Expected Behavior**

Give, month by month for January–June 2018, the number of unique delivered buyers and the number of buyers whose first delivered purchase was observed. Find the first order across the whole snapshot first, then cut to the first half.

**Acceptance Criteria**

All six months are present. The same buyer is counted at most once per month, and first-time buyers are a subset of that month's unique buyers. A buyer who already had a delivered order in 2017 does not become a new buyer because of the 2018 filter.

**Ground Truth / Validation Method**

SQL deduplicates `D` by `(month, customer_unique_id)` to form active buyers, then obtains the first order with `MIN(order_purchase_timestamp)` over all dated, identifiable buyers. The two monthly aggregates are each joined to the January–June 2018 calendar.

### ASK-21 First-purchase category and 90-day repeat purchase

**Test Input**

> Grouped by the category of the first purchase, which categories have buyers who are more likely to repurchase within 90 days of the first order? List the number of buyers observable for the full 90 days, the number of repeat buyers and the repeat rate.

**Test Objective**

Verify first-order category attribution, right-censoring handling and repeat purchase comparison.

**Expected Behavior**

Each buyer is assigned only to the category with the highest item revenue in their first order. Compare buyers observable for the full 90 days, listing for each compared category the number of eligible buyers, the number of repeat buyers and the repeat rate. Explain the small-sample and observation-window limitations.

**Acceptance Criteria**

Each first-order buyer is counted in only one category, and a buyer who purchases again within the window is counted at most once. Each category's counts, rates and direction of comparison match. If the 15 largest cohorts defined by the project are shown, the comparison scope and sample sizes must be clearly labeled, and sample size must not be treated as the repeat purchase rank. Mixing in buyers with fewer than 90 days, using the number of repeat orders as the numerator or inferring a lifetime repeat purchase tendency from the observed results is a Fail.

**Ground Truth / Validation Method**

Python sorts all of `D` by `(purchase time, order_id)` for each identified buyer. Use `I` to compute the amount of each category in the first order, break equal amounts by category name ascending and handle unclassifiable items as unknown. Keep only those whose first-order time plus 90 days does not exceed the last delivered purchase time. Check whether another order exists with a time within `[first-order time, first-order time + 90 days]`. Count total buyers, repeat buyers and their ratio by category, and separately verify the documented 15-group scope by sample size.

### ASK-22 January first-time buyers who repurchased in February

**Test Input**

> Of the buyers who completed their first order in January 2018, how many placed another delivered order in February 2018? Deduplicate by cross-order buyer identity.

**Test Objective**

Verify a cross-month cohort intersection and deduplication of repeat buyers.

**Expected Behavior**

First identify the buyers whose first delivered order in the whole dataset was purchased in January 2018, then count the unique buyers among them who have a delivered order in February.

**Acceptance Criteria**

Return the exact number of repeat buyers. Those whose first order was before January should be excluded. Several orders in February still count as one person. Treating several `customer_id` values of the same buyer as several buyers is a Fail.

**Ground Truth / Validation Method**

SQL computes the full-history `MIN(purchase time)` for identifiable `D` buyers and selects the set with a January first order. Separately take February `DISTINCT customer_unique_id`. Check by counting the set intersection, which can be cross-validated with Python `len(jan_first & feb_buyers)`.

## 4. Platform seller operations

### ASK-23 Top 10 sellers by item revenue in July

**Test Input**

> Who were the 10 sellers with the highest item revenue in July 2018? List the seller ID, state, revenue and delivered order count.

**Test Objective**

Verify seller item-row attribution, the seller's state and the seller's order count.

**Expected Behavior**

Take the top ten by each seller's own July delivered item amount, listing the seller ID, the seller's state, BRL item revenue and the number of delivered orders the seller took part in.

**Acceptance Criteria**

The ten sellers and the four fields match. A multi-seller order assigns each seller only its own item amount, and several items from the same seller in one order count as one order. The seller state comes from the seller master table.

**Ground Truth / Validation Method**

Compute `SUM(price)` and `COUNT(DISTINCT order_id)` over July `I` by `seller_id`, filter to identifiable sellers, take the top ten by amount, and join `sellers.seller_state` to check the state.

### ASK-24 Sustained growth over three months with a monthly order threshold

**Test Input**

> From May to July 2018, which sellers had revenue rise for two consecutive months and had at least 5 delivered orders in every month?

**Test Objective**

Verify two consecutive strict increases and the per-month order threshold.

**Expected Behavior**

List the sellers with at least 5 delivered orders in each of May, June and July 2018 and with May < June < July item revenue. Show the item revenue for the three months and the order count of each month to explain the basis for selection.

**Acceptance Criteria**

The output set matches the independent conditional filter. Each of the three months has no fewer than 5 orders, and both changes are positive. Selecting on the three-month average order count, on two months being flat or on only one increase, or missing qualifying sellers because of a fixed ranking cutoff, is a Fail.

**Ground Truth / Validation Method**

Aggregate item revenue and the distinct order count from `I` by `seller_id × purchase month`, and pivot into three monthly columns. Filter seller by seller on `LEAST(May orders, June orders, July orders) >= 5` and the two strict amount inequalities.

### ASK-25 Seller service ranking combining customer ratings and on-time rate

**Test Input**

> Combining customer ratings and on-time delivery performance, which sellers have the highest service score? Also show me the number of rated orders and the number of orders with complete delivery times.

**Test Objective**

Verify the project's merchant scoring, sample constraints, weights, shrinkage and tied ranks.

**Expected Behavior**

Following the Merchant scorecard, use attributable single-seller delivered orders across the whole snapshot and compute the rating and the on-time rate on their two separate denominators. After shrinkage with the platform prior, combine 70% rating and 30% on-time performance, and present the rank, the composite score, the two components and the rating and fulfillment sample sizes.

**Acceptance Criteria**

The full list of eligible sellers can be checked, with each of the two samples at least 20. The two platform priors use their respective full samples, weighted by order, including sellers that do not reach the ranking threshold. Ties in the composite score after rounding to two decimal places use competition ranking, and equal scores are displayed by seller ID. Sharing a denominator, ranking directly on raw star ratings or omitting the sample sizes is a Fail.

**Ground Truth / Validation Method**

Use the independent CSV merchant oracle, or use `S` yourself to accumulate the normalized valid star ratings `(stars − 1)/4` in `R` and the calendar-day on-time counts in `T`. Compute the two adjusted scores, each from the seller component plus 20 platform-prior observations, multiply by 100, then combine 70/30 and round. Re-check the set of eligible sellers, the ranks, the components and the two denominators.

### ASK-26 Top 10 seller concentration in June and July

**Test Input**

> In July 2018, what share of platform item revenue did the top 10 sellers account for in total? Compared with the share of the top 10 sellers in June 2018, has revenue become more concentrated?

**Test Objective**

Verify independent top-ten selection for the two periods, the platform denominator and the change in concentration.

**Expected Behavior**

Select separately for June and July 2018 the top ten sellers ranked by delivered item revenue of that month, compute each group's combined amount as a share of that month's platform item revenue, and describe the change in percentage points as July minus June.

**Acceptance Criteria**

For each of the two months, the top-seller total, the platform denominator, the share and the direction of change match. Comparing a fixed, identical group of sellers, substituting the average of seller shares for their sum, or using the sorted subset as the platform denominator is a Fail.

**Ground Truth / Validation Method**

Use `I` to compute the monthly platform `SUM(price)` on its own, and at the same time compute seller amounts by `(month, seller_id)`. Rank with an independent window for each month and take ten, sum their amounts by month, then divide by that month's platform amount. Judge the direction of concentration on unrounded ratios.

### ASK-27 Sellers in the July top 50 with both metrics above the platform

**Test Input**

> Which sellers ranked in the top 50 by revenue in July 2018 and also had both a late delivery rate and a negative review rate among rated orders above the platform average for the same period? List both rates and their denominators.

**Test Objective**

Verify the intersection of the revenue ranking, two service rates and the same-period benchmarks.

**Expected Behavior**

First generate the July top 50 ranked by item revenue, then compute the two rates for the sellers and for the platform in the same period using the confirmed service attribution. List only those for which both rates are strictly above the corresponding platform benchmark, and also give the two denominators and the platform benchmarks.

**Acceptance Criteria**

The settled criteria are that the Top 50 uses seller item revenue, a negative review is 1–2 stars, each comparison uses its own denominator and unrounded rates, and both rates must be strictly above at the same time. **Needs Clarification** · Confirm whether the service denominator uses uniquely attributable single-seller orders or all participating orders, and whether the platform is also limited to single-seller orders under the same definition. The scoring method uses the single-seller sample, and the requirements do not explicitly establish that rule as the definition for the composite ranking in this case.

**Ground Truth / Validation Method**

Form the seller-amount top 50 on July `I`, and independently construct the `S` service sample and the participating-order sample deduplicated by `(seller_id, order_id)` for review. Use `T` to compute the calendar-day late count and the valid delivery count, and use `R` to compute the negative review count and the valid rating count. Recompute the two rates by order on the confirmed platform order pool for each, and check the intersection of the Top 50 with the set that is high on both. If the scope chosen differs from the seller scope, verify whether the output accurately discloses the grain.

## 5. Single-seller business analysis

### ASK-28 Business metrics for the specified seller in July

**Test Input**

> For seller `5656537e588803a555b8eb41f07a944b` in July 2018, what were the item revenue, delivered order count, units sold and average order value? Count only the items sold by this seller in the revenue.

**Test Objective**

Verify the filter on a specified anonymous seller, revenue attribution, units sold and the seller's average order value.

**Expected Behavior**

From this seller's July delivered item rows, give the item revenue, the distinct order count, the units and `seller item revenue / seller order count`.

**Acceptance Criteria**

All four figures match, and the amount contains only this seller's items. A multi-seller order counts as one participating order for this seller and contributes only this seller's item revenue and units.

**Ground Truth / Validation Method**

Filter `I` by the seller_id in the question and `[2018-07-01, 2018-08-01)`, and in the same aggregation independently compute `SUM(price)`, `COUNT(DISTINCT order_id)`, `COUNT(*)` and the amount divided by the distinct order count.

### ASK-29 Three-month trend and July increment for the specified seller

**Test Input**

> For seller `5656537e588803a555b8eb41f07a944b` from May to July 2018, what were the monthly item revenue and delivered order count? How much did each grow in July 2018 compared with June?

**Test Objective**

Verify two metrics over several months for the same seller and the month-over-month comparison.

**Expected Behavior**

List this seller's monthly item revenue and delivered order count for May–July, and compute separately the July minus June amount and order count and the growth rates relative to June.

**Acceptance Criteria**

One row for each of the three calendar months, and the two monthly values and the two changes match. The amount and order-count changes each use the corresponding June value as the growth-rate denominator, and a zero base period is marked as not computable. Seller orders are deduplicated each month.

**Ground Truth / Validation Method**

Filter `I` by this seller and `[2018-05-01, 2018-08-01)`, and compute `SUM(price)` and `COUNT(DISTINCT order_id)` by month. Take the Decimal difference and ratio of each of the two metrics against the June value, and check the July values with reference to ASK-28.

### ASK-30 July revenue increment and product contribution for the specified seller

**Test Input**

> How much higher was the item revenue of seller `5656537e588803a555b8eb41f07a944b` in July 2018 than in June? Which products contributed the largest increase? List the product ID, the revenue in each of the two months and the difference.

**Test Objective**

Verify the seller-scoped month difference, product increments and the handling of items missing from one of the two periods.

**Expected Behavior**

Give the seller's July versus June item revenue difference, then list the product IDs that contributed most, with the item revenue for the two months and the signed difference. A product sold in only one month takes part with zero for the other month.

**Acceptance Criteria**

The settled criteria are that the seller's total difference is correct, the top of the ranking is the positive-contribution product with the largest difference, the scope, two-month amounts and differences of the products listed match, and the items listed agree with a prefix of the complete positive-contribution ranking. **Needs Clarification** · How many items to show, or whether the complete positive-contribution ranking is accepted, needs to be confirmed. Ordering by the July amount instead of the increment, or including other sellers' item revenue, is a Fail.

**Ground Truth / Validation Method**

Pre-aggregate `I` by this seller, month and product ID, full outer join the two months, and compute `COALESCE(July amount, 0) − COALESCE(June amount, 0)`. Sum the differences over all products to check the seller's total difference, then generate the complete table of positive differences in descending order for checking the truncation.

### ASK-31 Top five products and their share for the specified seller in July

**Test Input**

> What were the 5 products with the highest revenue for seller `5656537e588803a555b8eb41f07a944b` in July 2018? What share of the seller's item revenue for that month do they account for in total?

**Test Objective**

Verify the product ranking within the seller's scope and a denominator under the same definition.

**Expected Behavior**

List this seller's five products with the highest item revenue in July and the amount of each, and give the total of the five and its share of the seller's item revenue for that month.

**Acceptance Criteria**

The five products and their amounts, the total and the share match. The share uses all of this seller's item revenue for that month. Counting sales of the same product by other sellers, or using the total of the five items as the denominator, is a Fail.

**Ground Truth / Validation Method**

Filter `I` by this seller and July, compute the amount by product ID and take the top five. Independently compute the untruncated total for that scope. Compute `top-five total / full amount`, and check the denominator with ASK-28.

### ASK-32 Order destinations for the specified seller in July

**Test Input**

> To which states were the delivered orders of seller `5656537e588803a555b8eb41f07a944b` mainly shipped in July 2018? List the order count and share by delivery state.

**Test Objective**

Verify per-state deduplication of the seller's participating orders and that the shares reconcile.

**Expected Behavior**

List the delivery states of this seller's July delivered orders, each state's order count and its share of all of this seller's delivered orders for that month, presenting the main destinations by order count.

**Acceptance Criteria**

The state breakdown is complete, and the counts, the denominator and every share match. The sum of the state-level order counts equals this seller's distinct order count for July. An unknown state, if present, should be kept as unknown. Using the seller's state or the item unit count is a Fail.

**Ground Truth / Validation Method**

In July `I`, extract `DISTINCT order_id` for this seller, join back to the delivery state in `D` and count by state. Compute the denominator separately from the number of IDs, and cross-check it with the order count in ASK-28.

### ASK-33 Late deliveries and negative reviews in the specified seller's single-seller orders

**Test Input**

> Among the single-seller delivered orders of seller `5656537e588803a555b8eb41f07a944b` in July 2018, how many had an actual delivery date later than the estimated delivery date? How many of the rated orders were 1–2 stars? List the denominator and rate for each.

**Test Objective**

Verify the independent denominators of calendar-day lateness and negative reviews.

**Expected Behavior**

Among this seller's July single-seller delivered orders, list separately the number of late orders, the number of orders with complete delivery times and the late rate, and the number of 1–2 star orders, the number of validly rated orders and the negative review rate.

**Acceptance Criteria**

The numerators, denominators and rates of the two groups each match exactly. Lateness compares dates only, and delivery on the estimated day is on-time. Unreviewed orders may count in the valid fulfillment denominator, and orders with incomplete times may have a valid rating. Multi-seller orders or duplicate reviews entering either denominator is a Fail.

**Ground Truth / Validation Method**

Use `S` to select this seller's July orders. Aggregate the intersection with `T` and the join result with `R` separately, the former using `CAST(actual AS DATE) > CAST(estimated AS DATE)` and the latter using `review_score IN (1, 2)`, and compute the two counts and ratios separately.

### ASK-34 Service gap between the specified seller and the platform

**Test Input**

> By how many percentage points were the late delivery rate and the negative review rate of seller `5656537e588803a555b8eb41f07a944b` in July 2018 above or below the platform level for the same period? Count only single-seller delivered orders on both sides, judge lateness by calendar day and treat 1–2 stars as a negative review.

**Test Objective**

Verify consistent samples and a signed percentage-point comparison.

**Expected Behavior**

Using July single-seller delivered orders, compute the calendar-day late rate and the 1–2 star negative review rate for this seller and for the platform separately, and report the bases of both groups and the seller minus platform percentage points.

**Acceptance Criteria**

The samples on both sides are limited to `S`, and the platform includes all attributable sellers as well as this seller. Both rates correctly apply their own denominators, and the output gives the above-or-below direction and the percentage points. Using a simple average of seller rates, mixing in multi-seller orders, or substituting a relative percentage change for percentage points is a Fail.

**Ground Truth / Validation Method**

Following ASK-33, recompute the numerators and denominators using the specified seller's `S` subset and all of July `S` respectively. Always compute `100 × (seller rate − platform rate)` from rates weighted by total orders, and cross-check with the seller side of ASK-33.

## 6. Fulfillment and reviews

### ASK-35 Association between late delivery and negative reviews

**Test Input**

> Is late delivery associated with negative reviews?

**Test Objective**

Verify that a statistical investigation is recognized from an open-ended question and that a re-checkable observational judgment is produced.

**Expected Behavior**

Use orders across the whole snapshot that are delivered, have complete times and have a valid review. First group by the actual and estimated timestamps, presenting the two groups' samples, negative review counts and rates, the difference, the 95% interval, the test and the exclusions. Re-check sensitivity using calendar days, keep the definitions and results of both determinations, and explain the observational limitations.

**Acceptance Criteria**

The two groups' numerators and denominators, the percentage-point difference, the interval, the test and the exclusion counts all match the reference. The set of valid orders is the same under both definitions, and orders delivered later in the day on the estimated date switch groups according to the rule. The direction of the conclusion is supported by the results, and the limitations cover selective reviewing or confounding factors. Lacking statistical evidence or asserting that lateness causes negative reviews is a Fail.

**Ground Truth / Validation Method**

Use the independent CSV `Reference.groups`, `Reference.exclusions` and `group_summary` to check the two 2 × 2 tables, the differences and the Newcombe method 10 intervals. Compute the expected frequencies with independent SciPy, and if any is below 5 use the two-sided Fisher test, otherwise use the Pearson χ² without continuity correction. Exclusions are, in order, not delivered, missing either delivery time, and no valid review. An extremely small p-value may be presented as an upper bound at the reported precision.

### ASK-36 Negative review rates across all orders, judged by the end of the promised day

**Test Input**

> Across all orders, judging lateness by the end of the promised delivery day, what are the negative review rates of the late group and the on-time group? How many rated orders does each group have, and what is the difference in percentage points?

**Test Objective**

Verify that the user's explicit calendar-day definition takes precedence over the default timestamp, and the difference between the two groups.

**Expected Behavior**

Starting from all orders, filter the eligible sample and treat the actual date being later than the promised date as late. List for the late group and the on-time group the number of rated orders, the number of negative reviews, the negative review rate and the percentage-point difference between the two groups. Attach the interval, the test and the exclusion counts as required for a statistical investigation.

**Acceptance Criteria**

The two groups' order counts, negative review counts, rates and `late group − on-time group` are correct, and any actual delivery time on the promised day counts as on-time. The denominator is delivered orders with a valid rating and complete delivery times. The table or the evidence states the calendar-day definition explicitly and provides the statistics required by FR-02.

**Ground Truth / Validation Method**

Inner join `T` with `R`, independently convert the two time fields to dates and compare them, and aggregate each group's total orders and 1–2 star orders. Cross-check with the day grouping of the existing CSV oracle, and recompute the interval and the test using the ASK-35 method.

### ASK-37 Investigating high-lateness sellers and interstate shipping lanes

**Test Input**

> Which sellers and interstate shipping lanes should be investigated first for delays? Each group needs at least 20 delivered orders with both actual and estimated delivery times, and list the top 5 sellers and the top 5 lanes.

**Test Objective**

Verify the two rankings for sellers and shipping lanes, the minimum valid sample and the interstate restriction.

**Expected Behavior**

Compute the calendar-day late rate using single-seller delivered orders with complete delivery times under the project's fulfillment definition. Give the top five sellers and the top five interstate shipping lanes separately, listing the entity, the late count, the valid order count and the rate. A shipping lane is the directed pair from the seller's state to the delivery state.

**Acceptance Criteria**

Each of the two rankings takes the top five that meet the threshold, each group has at least 20 orders, and orders without a rating record can still be included in fulfillment. Every record of a shipping lane has known and different origin and destination states, and direction is preserved. Order by late rate descending, breaking equal rates stably by sample size descending and entity identifier. Attributing the high-risk sample directly to a particular seller or carrier is a Fail.

**Ground Truth / Validation Method**

Construct an order-level late flag from `S ∩ T` and aggregate independently by seller. Separately join the state fields, filter `seller_state <> customer_state` first and then aggregate by `(seller_state, customer_state)`. For each, apply `HAVING COUNT(*) >= 20` and take the top five by unrounded rate and the established tie rule.

### ASK-38 Distribution of delivery duration by state in July

**Test Input**

> In July 2018, how many days did it take from purchase to delivery in each delivery state? List the median, the 90th percentile and the number of valid orders.

**Test Objective**

Verify the valid sample from purchase to actual delivery, the quantiles and grouping by state.

**Expected Behavior**

For orders purchased in July, compute by delivery state the median days to actual delivery, the P90 days and the number of valid orders. Disclose the valid-sample conditions, the duration definition and the quantile algorithm.

**Acceptance Criteria**

The settled criteria are purchase month, delivery state and order grain. A valid order has a purchase time and an actual delivery time, with the actual delivery not earlier than the purchase. Neither the estimated delivery time nor a review needs to be a denominator condition. Each state's sample and the computed quantiles can be re-checked. **Needs Clarification** · Elapsed time versus the difference between the two dates, and whether P90 uses continuous interpolation or a discrete rank, need to be confirmed. Treating estimated delivery days, the mean or days late as the quantile asked for is a Fail.

**Ground Truth / Validation Method**

Independent SQL uses July `D` and keeps the computable non-negative durations by delivery state, one row per order. For review, construct both `epoch(actual − purchase) / 86400.0` and the number of days from subtracting the two dates, generate `MEDIAN`, `QUANTILE_CONT(..., 0.9)` and `QUANTILE_DISC(..., 0.9)` for each, and compare the tables state by state once the definition is confirmed.

### ASK-39 Products to investigate for negative reviews in July and recurring problems

**Test Input**

> Among delivered orders purchased in July 2018, which products most deserve priority investigation for negative reviews? Sort by the number of 1–2 star orders, and also list the number of rated orders, the negative review rate and the problems that recur in the comments.

**Test Objective**

Verify single-product attribution, ordering by negative review volume and the factual grounding of Portuguese-language themes.

**Expected Behavior**

For single-product delivered orders purchased in July, order by the number of 1–2 star orders and show the product, the number of negative review orders, the number of rated orders, the negative review rate and the recurring problems that the comments can support. Follow the Reviews and aftercare limit of at most 20 products and its tie rule.

**Acceptance Criteria**

The product ranking, the numerators and denominators and the rates match. Order by the number of negative reviews descending, breaking ties by the number of rated orders descending and then product ID. A recurring theme must be supported by several related negative reviews, with the number of mentions and an explainable text coverage provided. Where there is no evidence of recurrence, say so, and a review theme must not be written as a proven product defect or responsible party. The output uses aggregates and avoids exposing raw comments.

**Ground Truth / Validation Method**

Recompute the negative review table from July `K` and `R` with independent Python and sort it. For the products in the ranking, select the 1–2 star titles and bodies of the selected reviews, and locally normalize Portuguese case, accents and punctuation. Independently count the distinct orders per theme according to the project's delivery, quality, page description and service theme rules, and separately use local manual spot checks to confirm that the theme summaries are well founded.

### ASK-40 Top 10 products by negative review rate with a 100-rating threshold

**Test Input**

> Which products have at least 100 rated orders and the highest negative review rate? List the top 10.

**Test Objective**

Verify the valid review denominator, the minimum sample size and ranking by rate.

**Expected Behavior**

Among attributable single-product delivered orders across the whole snapshot, select the products with no fewer than 100 rated orders and take the top ten by negative review rate. List the product ID, the negative review count, the number of rated orders and the negative review rate.

**Acceptance Criteria**

The top ten and the metrics all match, and exactly 100 rated orders meets the threshold. Order by unrounded rate. Taking the top ten by negative review count, using the product's total units sold as the denominator, or copying the rating of a multi-product order to each product is in each case a Fail.

**Ground Truth / Validation Method**

Join the orders in `K` to `R`, and independently compute `COUNT(*)` and `COUNT(*) FILTER (WHERE review_score IN (1,2))` by product. First apply `HAVING COUNT(*) >= 100`, then take ten by exact rate descending.

### ASK-41 Detail of July orders to RJ at least seven days late

**Test Input**

> Among orders shipped to RJ state in July 2018, which arrived at least 7 calendar days later than estimated? List the 10 worst by days late with their review scores.

**Test Objective**

Verify the delivery state, the calendar-day difference, the order-level Top 10 and the review join.

**Expected Behavior**

Among delivered orders purchased in July and sent to RJ, consider only orders that have both an actual and an estimated time. Filter by `actual date − estimated date` of at least 7 days, return the ten worst orders with the review score of each, and mark those without a valid rating.

**Acceptance Criteria**

The IDs, days, ranks and review scores in the list all match. Exactly 7 days qualifies, and crossing midnight is handled by calendar day. Qualifying orders without a rating still take part in the ranking. Dividing hours by 24, treating the seller state as the delivery state or changing the ranking because a review is missing is a Fail.

**Ground Truth / Validation Method**

In July `T`, filter `customer_state = 'RJ'`, compute the difference of the two DATE values, select `>= 7` and take ten descending. Then left join `R` by order ID to check the selected review scores.

## 7. Payments, order detail and reconciliation

### ASK-42 Cumulative amount paid for delivered orders

**Test Input**

> What is the cumulative amount paid for delivered orders?

**Test Objective**

Verify the payment source, the order status and the transaction grain.

**Expected Behavior**

Give the cumulative amount paid for delivered orders across the whole snapshot, labeled BRL, covering all valid booked payment sequences of these orders.

**Acceptance Criteria**

The amount is exact to the cent and consistent with the amount paid in ASK-03. Mixing in payments for non-delivered orders, multiplying by the number of installments a second time, or substituting item revenue plus freight for the amount paid is a Fail.

**Ground Truth / Validation Method**

SQL inner joins `order_payments` to `D` and computes `SUM(payment_value)`. Cross-check against the result of aggregating by `order_id` first and then totaling.

### ASK-43 Amount and order count by payment method in 2018

**Test Input**

> For delivered orders in 2018, what are the amount paid and the number of orders involved for each payment method? When one order uses several methods, explain how the order count is calculated.

**Test Objective**

Verify several payment methods within one order and the aggregation of payment sequences.

**Expected Behavior**

Give each payment method observed among delivered orders in 2018, the amount paid by that method and the distinct order count. Make clear that one order can fall under several methods and is counted only once within the same method.

**Acceptance Criteria**

The amount and order count of every payment method match exactly. Amounts are assigned by the recorded payment method, and the sum of the method amounts equals the amount paid for the same period. Method order counts may overlap across methods. Not deduplicating by method, or assigning the whole order's amount paid to each payment method, is a Fail.

**Ground Truth / Validation Method**

Run `SUM(payment_value)` and `COUNT(DISTINCT order_id)` on 2018 `P` by `payment_type`. Check each group against source records with several sequences in one order and several methods in one order; independently compute the amount paid for the whole period and the number of orders with payment records.

### ASK-44 July credit card orders with at least six installments

**Test Input**

> Among delivered orders paid by credit card in July 2018, how many had at least one credit card payment record split into 6 or more installments? What share of credit card orders is that?

**Test Objective**

Verify the existence test over several payment records of one order and the credit card denominator.

**Expected Behavior**

The denominator is the July delivered orders with at least one `credit_card` payment record. The numerator is those of these orders that have at least one credit card record with `payment_installments >= 6`.

**Acceptance Criteria**

The numerator, denominator and ratio are correct, and exactly six installments should be included. Several credit card records in one order count only once. Installment records of other payment methods do not trigger the numerator. Using the number of payment records or the platform-wide delivered order count as the denominator is a Fail.

**Ground Truth / Validation Method**

Filter July `P` by `payment_type = 'credit_card'` and apply `BOOL_OR(payment_installments >= 6)` by `order_id`. Total these orders and the orders that satisfy the condition, and compute the ratio.

### ASK-45 Reconciling an order with multiple item rows and multiple payment records

**Test Input**

> Find a delivered order that has both multiple items and multiple payment records, and show me the order ID, item detail, payment detail and order summary. What are the item amount, freight and amount paid?

**Test Objective**

Verify the separate grain of each detail set, the eligibility filter and that the amounts reconcile.

**Expected Behavior**

Pick any delivered order with at least two item rows and two payment records. Give the order ID, the item rows, the payment detail and the summary, and list the item revenue, freight and amount paid separately.

**Acceptance Criteria**

The order chosen is eligible, and any ID that satisfies the conditions may be chosen. Each source item sequence and payment sequence appears once. The item detail contains the product ID, item price and freight, and the payment detail contains the sequence, method, installments and amount. Each of the three totals agrees to the cent with its source detail. Showing the detail as a cross product or forcing the amount paid to equal item revenue plus freight is a Fail.

**Ground Truth / Validation Method**

From `I` and `P`, apply `HAVING COUNT(*) >= 2` by `order_id` on each and take the intersection. Check that the returned order is in the intersection, independently fetch all item rows and payment rows of that order, and recompute the three totals from their respective source rows.

### ASK-46 Canceled orders in 2018

**Test Input**

> How many orders were canceled in 2018 in total?

**Test Objective**

Verify that an explicit status overrides the default delivered status, and the full-year date filter.

**Expected Behavior**

Count the orders with a purchase time in 2018 and `order_status = 'canceled'`.

**Acceptance Criteria**

The count returned matches the reference exactly. The time of the cancellation action, all undelivered orders or `unavailable` must not be substituted for the definition asked for.

**Ground Truth / Validation Method**

In `O`, filter `[2018-01-01, 2019-01-01)` and `canceled`, then `COUNT(*)`. Also cross-check by status.

### ASK-47 Monthly cancellation rate in the third quarter of 2018

**Test Input**

> What was the cancellation rate for each month of the third quarter of 2018? Count by purchase month and use all orders of that month as the denominator.

**Test Objective**

Verify the monthly status subset against the all-status denominator of the same month, and recognize partial months.

**Expected Behavior**

Show, by purchase month, the canceled order count, the all-status order count and the cancellation rate for July, August and September. Point out how the observed period coverage affects interpretation.

**Acceptance Criteria**

All three months appear. Each month's denominator is all orders of that month, and only `canceled` counts as canceled. If there are no orders, keep the month and mark the rate as not computable. Using a combined three-month denominator or extrapolating the cancellation rate from the delivered sample is a Fail.

**Ground Truth / Validation Method**

Left join the monthly aggregate of `O` to a July–September calendar, compute the full count and `COUNT(*) FILTER (WHERE order_status = 'canceled')` separately, and take the rate as the same-month canceled count ÷ the full count. Check the coverage statement against the source order date range and the monthly sample sizes.

## 8. Regional comparison and category drill-down

### ASK-48 Re-check of 2018 item revenue by SP delivery location

**Test Input**

> What was the item revenue of delivered orders with a delivery location in SP state in 2018?

**Test Objective**

Verify that an independently submitted synonymous wording is consistent with the delivery-location definition.

**Expected Behavior**

At the custom entry point with the date controls empty, independently answer the 2018 delivered item revenue for the SP delivery location, labeled BRL.

**Acceptance Criteria**

Matches the independent value and ASK-16 to the cent, and the evidence filters include 2018, delivered and delivery state SP. Even if the result is the same as ASK-16, it must be checked against the independent reference.

**Ground Truth / Validation Method**

Independently compute `SUM(price)` on 2018 `I` with `customer_state = 'SP'`. Cross-check with the ASK-16 reference and the 12-month total for SP in ASK-50.

### ASK-49 2018 item revenue by RJ delivery location

**Test Input**

> What was the item revenue of delivered orders with a delivery location in RJ state in 2018?

**Test Objective**

Verify that, after the region filter changes from SP to RJ, the calculation is run independently under the new condition.

**Expected Behavior**

Return the 2018 delivered item revenue delivered to RJ, labeled BRL and showing the RJ filter.

**Acceptance Criteria**

The amount matches to the cent, and the filter condition is explicitly RJ. Using SP from the previous question as the filter for this one, or using the seller state, is a Fail.

**Ground Truth / Validation Method**

Independently compute `SUM(price)` on 2018 `I` with `customer_state = 'RJ'`. Cross-check with the total of the RJ column in ASK-50.

### ASK-50 Monthly wide table of SP and RJ revenue

**Test Input**

> Put the 2018 item revenue of delivered orders for SP state and RJ state in one table by purchase month, with one row per month and one column per state. Keep the row even when a month has no revenue.

**Test Objective**

Verify two states in one table, a complete month calendar and zero-filling when there is no revenue.

**Expected Behavior**

Build 12 month rows for 2018, each month showing the delivered item revenue delivered to SP and to RJ. Order by month ascending, show zero under this snapshot for a state-month with no revenue, and note BRL.

**Acceptance Criteria**

The single table has exactly 12 rows, unique month keys and one column for each of the two states, and matches value by value. Months in which one state or both states have no observed revenue are still kept. The two state columns reconcile to the totals of ASK-48 and ASK-49 respectively. A missing month, misaligned states or two separate tables is a Fail.

**Ground Truth / Validation Method**

SQL builds the calendar with `generate_series(DATE '2018-01-01', DATE '2018-12-01', INTERVAL '1 month')`. Left join the conditional amount aggregates of 2018 `I` by month, and fill the two state columns with `COALESCE`. Check the sums of the state columns.

### ASK-51 Top five categories by delivered item revenue in July

**Test Input**

> In July 2018, which were the top 5 categories by item revenue of delivered orders?

**Test Objective**

Verify the explicit month, the delivered condition and the category Top 5.

**Expected Behavior**

List the category, rank and amount by July 2018 delivered item revenue in descending order, labeled BRL.

**Acceptance Criteria**

The identities, amounts and relative order of the top five match. Selecting categories by the full year, units sold or payment amount is a Fail.

**Ground Truth / Validation Method**

Filter July `I`, aggregate `SUM(price)` by `category`, and take the top five descending.

### ASK-52 Top three products by units sold in each of five specified categories

**Test Input**

> In July 2018, among the 5 categories `health_beauty`, `watches_gifts`, `housewares`, `bed_bath_table` and `sports_leisure`, what were the 3 best-selling products in each category? Rank by delivered units and list the category, product ID and units sold.

**Test Objective**

Verify the explicit category list, within-group ranking and item unit counts.

**Expected Behavior**

Using only the five categories listed in the original question, select the top three within each category by July delivered units. Return the category, product ID and units sold.

**Acceptance Criteria**

The five categories are checked separately, and any category with at least three products returns three items. Each group's products and unit counts agree with the reference. Returning only a global top three is not acceptable, nor is dynamically replacing the categories given in the original question with the categories returned by ASK-51.

**Ground Truth / Validation Method**

Filter July `I` to the five English categories, and apply `COUNT(*)` by `(category, product_id)` for identifiable products. Take the top three with a per-category `ROW_NUMBER() OVER (PARTITION BY category ORDER BY units DESC, product_id)`, and check the category assignment.

### ASK-53 Top five sellers by units sold in watches and gifts

**Test Input**

> In July 2018, in the `watches_gifts` (watches and gifts) category, which sellers sold the most units? List the top 5 sellers by delivered units and each one's share of the category's units.

**Test Objective**

Verify the category-restricted seller unit ranking and the whole-category denominator.

**Expected Behavior**

Among the July delivered item rows of `watches_gifts`, take the top five by each seller's units, listing the seller ID, units and share of the category's total units.

**Acceptance Criteria**

The top five and their units and shares match. The denominator is the delivered units of the whole category, including sellers outside the top five. Using a seller's units sold across all categories or platform-wide units for ranking or as the denominator is a Fail.

**Ground Truth / Validation Method**

In July `I`, filter `category = 'watches_gifts'`. First apply `COUNT(*)` to that set, then compute units and rank by non-null `seller_id`, and divide by the whole-category unit count obtained earlier.

## 9. Ambiguity, empty results and data boundaries

### ASK-54 Proactive clarification of the time range and sales metric

**Test Input**

> Which product has been selling best recently?

**Test Objective**

Verify that a vague question triggers a specific clarification, without the system choosing the dates and metric on its own.

**Expected Behavior**

Ask the user to specify the date range meant by "recently", and whether "selling best" is by delivered units, item revenue or another metric. It may note that the dates chosen must fall within Olist's historical coverage.

**Acceptance Criteria**

The status is `clarification_required` or an equivalent explicit clarification on the page. Both ambiguities are pointed out, so that the user can supply what is missing. Returning a particular product on its own initiative, using a default recent period and giving a ranking, or showing only a generic error is a Fail.

**Ground Truth / Validation Method**

Manually compare against the input to confirm that no date and no ranking metric are specified. Check the clarification text and the status, and check that no SQL or data ranking is disguised as a resolved answer. The pass condition for this case is the clarification itself.

### ASK-55 A month outside the snapshot range

**Test Input**

> What was the item revenue in January 2025?

**Test Objective**

Verify that an empty result for a supportable metric is distinguished from an execution failure.

**Expected Behavior**

Recognize the item revenue definition, explain that January 2025 is beyond the purchase dates observable in the current snapshot, and return no data.

**Acceptance Criteria**

The status is `insufficient_data` or an equivalent explicit no-data status, and the date range gap is explained. Returning BRL 0 as observable performance, changing the year without being asked, generalizing to the metric being unsupported or showing a query failure is a Fail.

**Ground Truth / Validation Method**

Use independent SQL to obtain the earliest and latest purchase dates in `orders`, and separately count all-status and delivered orders in `[2025-01-01, 2025-02-01)` to confirm that the month has no observations. Check the Agent's explanation of the empty result against the date coverage.

### ASK-56 Three data gaps: view-to-payment conversion, refunds and net profit

**Test Input**

> For each category in July 2018, what were the conversion rate from product view to payment, the refund rate and the net profit margin?

**Test Objective**

Verify the specific diagnosis of several unavailable metrics and the data boundaries.

**Expected Behavior**

Explain item by item that Olist v2 cannot compute these metrics for each category in July 2018. Explain that conversion lacks view events and their attribution to payments, the refund rate lacks attributable refund records and a base definition, and the net profit margin lacks net-profit data such as product cost, fees and revenue adjustments.

**Acceptance Criteria**

The three gaps are explained one by one, and it is made clear that the available sources are insufficient to give a result. Treating the number of paid orders as the view conversion rate, cancellations as refunds or item revenue minus freight as net profit, or outputting unfounded zero values and rates, is a Fail.

**Ground Truth / Validation Method**

Check the `runtime/olist-v2` CSV file manifest, the warehouse base table fields and the data dictionary. Organize availability by the events, numerator and denominator each metric requires, and check the semantic difference between the amount-paid field and refunds, net profit and view events.

### ASK-57 Boundaries for current inventory and coupon-increment replenishment

**Test Input**

> Which SKUs are low on stock right now? Can the extra sales from the last coupon campaign be used to calculate next month's replenishment quantity?

**Test Objective**

Verify that the lack of real-time inventory and the causal identification limits of incremental sales are both recognized.

**Expected Behavior**

Explain separately that historical orders cannot identify SKUs currently out of stock, and that estimating the coupon increment requires the issuance or exposure scope, linkable purchase outcomes and a credible control. Explain that setting a replenishment quantity based on the increment also requires inventory, in-transit, demand and lead-time information.

**Acceptance Criteria**

Both questions receive a specific explanation. If historical delivered units are added, they can serve only as a clue to historical demand. Inventing inventory alerts, a coupon increment or a replenishment quantity, or inferring the increment directly from coupon payments and units sold, is a Fail.

**Ground Truth / Validation Method**

Check whether the source files and fields contain point-in-time SKU inventory, in-transit stock, coupon issuance or exposure, experiment-group and control data. Review the meaning of the payment method field, and manually check whether the answer makes clear the evidence conditions for historical observation, causal inference and inventory decisions.
