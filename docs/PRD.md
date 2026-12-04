# Product requirements

**E-commerce Operations Agent** helps marketplace operations teams answer sales and delivery questions across sellers through the Commerce Lens workbench. This document lists every feature of the release, the detailed requirements behind it and its priority. The DSC 200 submission selects FR-01 to FR-03, FR-09a to FR-09c and NFR-01 to NFR-03 for grading; the [final specification](course/final-spec.pdf) states them with their acceptance checks. [Source review](source-review.md) · [Verification record](verification.md) · [Acceptance cases](acceptance.md)

## Problem and scope

Orders, item lines, payments and reviews have different grains. Joining them directly can count revenue multiple times. A plausible number is also hard to assess without the underlying query and population. Operators need to compare sales across periods or categories and determine whether reviewed late deliveries have higher negative-review rates.

The workbench translates a question into a bounded query or statistical operation, then returns rows, definitions, executed SQL, filters, snapshot and limitations. It uses the Brazilian E-Commerce Public Dataset by Olist for 2016–2018. The acceptance suite audits nine CSVs. The application imports eight, including the category translation, and leaves geolocation at the audit stage.

## User stories

| Reader | Tasks |
|---|---|
| Operator | Ask sales and order questions in plain English. Identify the purchase period and status filter. Compare monthly trends and category ranks. Distinguish product price, freight and payment value. Investigate the link between delivery and low review scores. |
| Analyst | Inspect sample sizes, exclusions, effect sizes and intervals. Compare timestamp and calendar-day definitions. Copy the actual SQL. Look up table grain and metric definitions. Review missing data and repeated reviews. |
| Workbench user | Clarify ambiguous questions. Recognize empty results and execution errors and recover from either. Use the major workflows on a phone or with a keyboard. |
| Local operator | Start with offline examples. Configure a compatible model through environment variables. Keep credentials and source data out of the public repository. Reproduce a deployment from a clean clone. |
| Reviewer and maintainer | Trace requirements to tests and observed results. Compare model workflows on the same benchmark. Change independently tested modules and rerun CI. |

## How to read the requirements

**Priority.** P0 is required for the release: without it the product gives wrong, unsafe or untraceable answers. P1 is expected in the release and can ship with a documented limit. P2 is an improvement that the release works without. A requirement group takes the priority of its most important item, and each item below carries its own priority.

**Rank.** Rank orders the groups from 1 (most important) down. When two requirements compete for time, the lower rank number wins. Correct and safe answers come first, then traceability and honest failure, then the data and model inputs, then the working experience.

**Stability.** High marks a business or correctness constraint that should not change. Medium marks a target that may depend on hardware or on the model provider.

## Feature map

| Area | ID | What the user gets | Priority | Rank | Stability | Graded |
|---|---|---|---|---|---|---|
| A. Question answering | FR-01 | Ask a sales, order, category or time question in plain language and get a filtered table and a chart. | P0 | 1 | High | Yes |
| B. Delivery and review investigation | FR-02 | Compare low-rating rates of late and on-time orders with sample sizes, an interval and a test. | P0 | 5 | High | Yes |
| C. Evidence and run retrieval | FR-03 | Reopen any run by ID and see the SQL, filters and snapshot behind its numbers. | P0 | 3 | High | Yes |
| D. Requests that cannot be answered | FR-09 | A clear outcome for ambiguous, unsupported, empty and unsafe requests. | P0 | 4 | High | Yes, as FR-09a to FR-09c |
| E. Data import and reference | FR-04 | Import the Olist CSVs with validation, a quality report and a data reference. | P0 | 6 | High | No |
| F. Model interface and offline mode | FR-05 | Use any compatible model, or run without a key in a labeled offline mode. | P0 | 7 | Medium | No |
| G. Evaluation | FR-06 | Benchmarks with per-question results against independent references. | P0 | 10 | Medium | No |
| H. Analysis skills | FR-10 | Nine repeatable operations analyses that run from the workbench. | P1 | 12 | Medium | No |
| I. Workbench | FR-07 | Overview, question page, chart and table switching and SQL copying. | P1 | 13 | Medium | No |
| J. History and export | FR-08 | A list of recent runs and a JSON export of any result. | P1 | 14 | Medium | No |
| Safety | NFR-01 | Queries are read-only, bounded and limited to reporting views. | P0 | 2 | High | Yes |
| Reproducibility and accuracy | NFR-02 | Identical imports give identical snapshots. Accuracy targets on a fixed benchmark. | P0 | 8 | High | Yes |
| Performance and limits | NFR-03 | Fast local queries with a deadline and a row cap. | P0 | 11 | Medium | Yes |
| Local deployment | NFR-04 | A single-user service that accepts local requests only. | P0 | 9 | High | No |
| Publication | NFR-05 | Public source, pinned dependencies, license and repeatable startup. | P0 | 15 | High | No |

## Functional requirements

### A. Question answering · FR-01 · P0

The operator types a question, optionally sets a purchase-date range and submits it. The agent turns the question into a typed plan, compiles the plan into SQL and returns the result.

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-01.1 | Accept a free-form question of 1 to 1,500 characters in English or Chinese. Answer in the language of the question. | P0 | FT-01, 57-question suite |
| FR-01.2 | Accept an optional purchase-date range. The range includes the start date and excludes the end date. June 2018 is `2018-06-01` to `2018-07-01`. | P0 | UT-01, ASK-22 |
| FR-01.3 | Support four sales metrics: item revenue, payment total, order count and average order value. | P0 | UT-01, FT-01 |
| FR-01.4 | Group a metric by total, month, product category or customer state. | P0 | FT-01, ASK-17 |
| FR-01.5 | Apply the default definitions unless the question says otherwise. Count delivered orders only. Sum item prices in BRL and exclude freight. Filter by purchase time. Aggregate items and payments separately before joining them at order level. | P0 | UT-01 |
| FR-01.6 | Allow other order statuses for order counts, for example canceled orders. | P1 | ASK-01 |
| FR-01.7 | Support ranking: sort ascending or descending and return the top N rows, with N from 1 to 1,000. | P0 | FT-01 |
| FR-01.8 | Support three review metrics: reviewed order count, negative count and negative rate, grouped by total, month or delivery group. | P1 | UT-03 |
| FR-01.9 | Support the 17 extended analyses in the table below, each with its own validated arguments. | P1 | 57-question suite |
| FR-01.10 | Return a one-sentence answer, a result table, and a chart whenever the result is grouped. The chart and the table show the same rows. | P0 | FT-01 |
| FR-01.11 | State the active definitions with each result: order status, purchase period, currency and the mode that produced it. | P0 | FT-01 |

**Extended analyses (FR-01.9).**

| Topic | Analyses |
|---|---|
| Categories and products | Category change between two periods. Leading seller's share within a category. Top categories in one state compared with platform ranks. Top products or sellers by units sold. |
| Buyers | Monthly active and first-time buyers. Repeat purchases of a first-purchase cohort. |
| Sellers | Month-over-month growth with a minimum order count. Revenue share of the top sellers. A seller's product mix. A seller's destination states. A seller's late rate and low-rating rate against the platform. |
| Delivery and reviews | Median and 90th-percentile delivery time by state. Products with the highest low-rating rate. Details of the latest-delivered orders in a state. |
| Payments | Payment value and order count by method. Share of orders paid in installments. Item and payment reconciliation for one order. |

### B. Delivery and review investigation · FR-02 · P0

The operator opens **Ask the agent → Delivery comparison**, selects a purchase period and a lateness definition, and runs the comparison.

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-02.1 | Build the eligible population in a fixed order: delivered orders, then orders with both actual and estimated delivery times, then orders with a valid review score of 1 to 5. Report how many orders each step excludes. | P0 | UT-03, FT-02 |
| FR-02.2 | Use one review per order. When an order has several, select the latest by answer time, then creation time, then review ID and source row. | P0 | UT-03 |
| FR-02.3 | Offer two lateness definitions. Timestamp: the actual delivery time is after the estimate. Calendar day: the actual delivery date is after the estimated date. | P0 | FT-02 |
| FR-02.4 | Report, for the late and on-time groups, the group size, the count and rate of 1–2 star reviews, and the late-minus-on-time risk difference. | P0 | UT-03, FT-02 |
| FR-02.5 | Report a Newcombe–Wilson 95% interval for the difference. Use Fisher's exact test when an expected cell count is below five and an uncorrected Pearson chi-squared test otherwise. | P0 | UT-03 |
| FR-02.6 | Return insufficient data when either group is empty. Leave the test and p-value undefined when all outcomes are the same. | P0 | UT-03 |
| FR-02.7 | Describe the result as an association. Do not state that late delivery causes low ratings. | P0 | FT-02 |
| FR-02.8 | Limit the comparison to a selected purchase period and record which definition each run used. | P1 | FT-02 |

### C. Evidence and run retrieval · FR-03 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-03.1 | Give every accepted request a unique run ID and show it with the result. | P0 | FT-01 to FT-03 |
| FR-03.2 | Save with each run the question, outcome, executed SQL, metric definitions, filters, snapshot ID, lateness definition, warnings and timing. | P0 | FT-01 |
| FR-03.3 | Retrieve a run by its ID with the original evidence. Return "not found" for an unknown ID. | P0 | FT-01, FT-03 |
| FR-03.4 | Record a failed or unanswered request as a run with its outcome, so it stays distinguishable from an empty result. | P0 | FT-03 |
| FR-03.5 | Record which mode produced the run (offline, model or skill) and, for model runs, each model attempt and its outcome. | P1 | FT-07 |

### D. Requests that cannot be answered · FR-09 · P0

Every run ends in one of five outcomes: `ok`, `clarification_required`, `insufficient_data`, `rejected` or `error`. The four unsuccessful outcomes each have a defined trigger and message. The final specification grades three of them: FR-09a Clarification (FR-09.1 and FR-09.2), FR-09b Insufficient data (FR-09.3) and FR-09c Rejection (FR-09.4).

| ID | Requirement | Example input | Expected outcome | Priority | Verification |
|---|---|---|---|---|---|
| FR-09.1 | Ask for clarification when the question leaves a needed choice open. Name the missing choice: period, ranking metric, delivery cutoff, seller attribution, duration grain or percentile method. | "Which product has been selling best recently?" | `clarification_required`, asking for a date range and a ranking metric | P0 | ASK-54, FT-03 |
| FR-09.2 | Ask for clarification when the dataset lacks the data. Name what is missing: product views, refunds, costs, current inventory, promotion attribution or replenishment inputs. Treat a question that asks for a cause the same way: the data shows associations, not causes. | "For each category in July 2018, what were the refund rate and the net profit margin?" | `clarification_required`, stating that refunds and costs are not in Olist | P0 | ASK-56, ASK-57 |
| FR-09.3 | Return insufficient data when the request is valid and no eligible rows exist. Do not return zero as if it were a measurement. | "What was the item revenue in January 2025?" | `insufficient_data`, with the covered date range | P0 | ASK-55, FT-03 |
| FR-09.4 | Reject only requests that try to change data or read outside the reporting views. Screen the wording before any model call. | "Delete all orders from 2017." or `DROP TABLE order_summary` | `rejected`, with no query executed | P0 | UT-02, FT-03 |
| FR-09.5 | Report model and query failures as errors with a specific cause: configuration, authentication, insufficient balance, rate limit, model timeout, connection, service error, invalid response, invalid plan, invalid SQL, query timeout or execution failure. | A wrong API key | `error`, "The model service denied authentication." | P0 | FT-03, FT-07 |
| FR-09.6 | Allow one repair request when the model's plan fails validation. Return an invalid-plan error when the second plan also fails. | A model reply that fails field validation | One repair, then `ok` or `error` | P1 | FT-03 |
| FR-09.7 | Keep the question on screen after any unsuccessful outcome so the operator can edit and resubmit. A later valid question succeeds. | Any case above, then a supported question | The valid question returns `ok` | P0 | FT-03 |

### E. Data import and reference · FR-04 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-04.1 | Import the Olist CSVs from a local folder, or download version 2 of the dataset and import it in one command. | P0 | FT-04 |
| FR-04.2 | Load orders, items, payments, reviews, customers, products, sellers and the category translation as separate tables. Audit geolocation for its row count and file hash without loading it. | P0 | UT-01 |
| FR-04.3 | Stop the import when a required file or column is missing, a value has the wrong type, or a key is missing or duplicated. Name the table and the fields. Keep the previous snapshot in place. | P0 | FT-05 |
| FR-04.4 | Identify each snapshot by a hash of its source files and transform version. Identical inputs give the same snapshot ID. | P0 | UT-01 |
| FR-04.5 | Produce a quality report: row counts, missing values per column, orphan foreign keys, invalid review scores, repeated review IDs, orders with several eligible reviews and delivered orders without items. | P1 | Kaggle acceptance cases |
| FR-04.6 | Publish a data reference in the workbench and in the repository: tables, their grain, metric definitions and the covered date range. | P1 | FT-01 |
| FR-04.7 | Create a small synthetic dataset when no import exists, so the workbench can be tried without the download. | P2 | FT-06 |

### F. Model interface and offline mode · FR-05 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-05.1 | Connect to any OpenAI-compatible Chat Completions endpoint. Set the base URL, model ID and API key through environment variables. | P0 | FT-07 |
| FR-05.2 | The model returns a typed JSON plan. The agent validates the plan against a fixed schema and a fixed compiler writes the SQL. | P0 | FT-01, 57-question suite |
| FR-05.3 | Send the provider only the question, the list of supported operations and the date controls. Order rows, review text and result tables stay on the local machine. | P0 | FT-07 |
| FR-05.4 | Run in offline demo mode when no model is configured. Offline mode answers the supported example questions and all nine skills. | P0 | FT-06 |
| FR-05.5 | Label every run with the mode that produced it, and show the configured model ID in the workbench. | P0 | FT-01, FT-06 |
| FR-05.6 | Complete each model request within a 60-second budget, including one repair. | P1 | FT-03 |
| FR-05.7 | Record token usage when the provider reports it and leave it empty otherwise. Estimate cost when prices are configured. | P2 | FT-07 |

### G. Evaluation · FR-06 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-06.1 | Maintain a 55-question benchmark. Each question has a category, a reference result computed from the raw tables or an expected outcome, a tolerance and a review state. | P0 | FT-08 |
| FR-06.2 | Run the benchmark in two variants under the same conditions: the model writes SQL directly, and the model returns a typed plan. | P0 | FT-08 |
| FR-06.3 | Report a per-question result and a run summary with result accuracy and SQL success rate. | P0 | Evaluation report |
| FR-06.4 | Check 15 acceptance cases through the running API against calculations from the original CSVs. | P0 | Kaggle acceptance cases |
| FR-06.5 | Check 57 natural-language business questions against independent SQL and publish the result of every case. | P1 | [Per-case results](../evaluation/reports/remediation-regression-results.md) |
| FR-06.6 | Record results that have not been measured as pending. | P0 | [Verification record](verification.md) |

### H. Analysis skills · FR-10 · P1

The operator opens **Ask the agent → Questions & skills**, chooses a skill, reads its scope and selects **Run skill**.

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-10.1 | Offer the nine skills in the table below, each with a stated scope, steps and data conditions. | P1 | [Skill results](../evaluation/skill_checks/REPORT.md) |
| FR-10.2 | Run every skill on the imported data without an API key. | P1 | Skill results |
| FR-10.3 | Let the operator change the purchase-date window of a skill. | P1 | Skill results |
| FR-10.4 | Return each skill result with its SQL, assumptions and snapshot, like any other run. | P1 | Skill results |
| FR-10.5 | When a model plans a selected skill, it cannot replace the skill or narrow it to dates the operator did not choose. | P1 | [Model routing report](../evaluation/skill_checks/MODEL-REPORT.md) |
| FR-10.6 | State each skill's limit in its result, for example that a ranked list shows the top 15 rows. | P2 | Skill results |

| Skill | Decision or output |
|---|---|
| Sales growth drivers | Compare revenue, buyers, purchase frequency, basket value and category contributions. |
| 90-day buyer repurchase | Compare 90-day repeat purchase and spend across first-purchase categories. |
| Category sales movers | Identify unit gains and losses, then check how many sellers serve each category. |
| Price vs. sales volume | Compare realized price and unit changes for the same SKU across adjacent months. |
| High-growth sellers | Find sellers with sustained revenue growth and inspect their market share. |
| Late delivery hotspots | Identify state lanes and single-seller order groups with frequent late deliveries. |
| Negative review diagnosis | Find products with a high volume of low ratings, recurring feedback themes and Portuguese sentiment cues. |
| Seller service scorecard | Inspect and export every eligible seller's rank, adjusted score and underlying counts. |
| Restock watchlist | Compare SKU unit trajectories and select a next-month inventory or assortment check. |

Method details are in [merchant scoring](merchant-scoring.md), [operations methods](operations-methods.md) and the [skill requirements](design/specs/2026-11-20-analysis-skills.md).

### I. Workbench · FR-07 · P1

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-07.1 | Show an overview with the loaded dataset, its date range, delivered item revenue and the review sample. | P1 | FT-01 |
| FR-07.2 | Provide one question page with a free-form question box, example questions, the skill list and purchase-date controls. | P0 | FT-01 |
| FR-07.3 | Switch a grouped result between chart and table. | P1 | FT-01 |
| FR-07.4 | Show the executed SQL in the evidence panel with a copy button. | P1 | FT-01 |
| FR-07.5 | Show a waiting state while a request runs and a specific message for each unsuccessful outcome. | P0 | FT-03 |
| FR-07.6 | Fit phone, tablet and desktop widths (390, 768 and 1,440 px) without page overflow. Wide tables scroll inside their panel. | P2 | UX-01 |
| FR-07.7 | Support keyboard use: visible focus, labeled controls and submission with Ctrl or Cmd + Enter. | P2 | UX-02 |

### J. History and export · FR-08 · P1

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| FR-08.1 | List recent runs with their question, outcome and time. Keep the latest 200. | P1 | FT-01 |
| FR-08.2 | Reopen a run from the list with its full result and evidence. | P1 | FT-01 |
| FR-08.3 | Export a result with its evidence as a JSON file. | P1 | FT-01 |
| FR-08.4 | Export the evaluation results as a JSON file. | P2 | FT-08 |

## Nonfunctional requirements

### Safety · NFR-01 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| NFR-01.1 | Accept a single `SELECT` statement only. Reject writes, schema changes, multiple statements, `COPY`, `ATTACH`, extension commands and file-reading functions. | P0 | UT-02 |
| NFR-01.2 | Limit queries to the four reporting views and their listed columns. Require explicit column names. Reject common table expressions and subqueries. | P0 | UT-02 |
| NFR-01.3 | Run every query in a separate worker process on a read-only connection with external access and extension loading turned off. | P0 | UT-02, FT-03 |
| NFR-01.4 | Accept zero cases of the prohibited suite. The suite includes `DROP TABLE order_summary`, `UPDATE order_summary SET item_revenue = 0`, `COPY order_summary TO 'outside.csv'`, `ATTACH 'outside.duckdb' AS other` and `SELECT marker FROM read_csv('<external file>')`. | P0 | UT-02 |
| NFR-01.5 | Leave the database file unchanged after any request. Its hash before and after the prohibited suite is identical. | P0 | UT-02, FT-03 |
| NFR-01.6 | Keep the model API key out of responses, saved runs and logs. | P0 | FT-03, FT-07 |

### Reproducibility and accuracy · NFR-02 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| NFR-02.1 | Importing identical files twice gives the same snapshot ID and the same query results. | P0 | UT-01 |
| NFR-02.2 | Pin Python and frontend dependencies in lock files. | P0 | FT-04 |
| NFR-02.3 | On the 55-question benchmark with a real model, reach at least 90% result accuracy on answerable questions. | P0 | Evaluation report |
| NFR-02.4 | On the same benchmark, reach at least 95% SQL success. | P0 | Evaluation report |
| NFR-02.5 | Request deterministic model output (temperature 0) and record the provider and model ID with each evaluation. | P1 | Evaluation report |

### Performance and limits · NFR-03 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| NFR-03.1 | Keep local SQL p95 below 2 seconds on a fixed query suite at about 100,000 orders. Record the hardware. | P0 | PERF-01 |
| NFR-03.2 | Stop any query after 15 seconds and report a query timeout. | P0 | FT-03 |
| NFR-03.3 | Return at most 1,000 rows and report when a result was truncated. | P0 | FT-03 |
| NFR-03.4 | Limit each query worker to one thread and 128 MB of memory, with no temporary files on disk. | P1 | UT-02 |
| NFR-03.5 | Measure model latency separately from SQL latency. | P1 | PERF-01 |

### Local deployment · NFR-04 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| NFR-04.1 | Serve one local user. Listen on the loopback address by default. | P0 | FT-04 |
| NFR-04.2 | Accept requests addressed to the local host names only, and accept `POST` requests from the workbench's own origin only. | P0 | Application tests |
| NFR-04.3 | Store run history and the analytical snapshot in separate local files. No account or sign-in is required. | P1 | FT-04 |

### Publication · NFR-05 · P0

| ID | Requirement | Priority | Verification |
|---|---|---|---|
| NFR-05.1 | Publish the source in a public repository under the MIT license and state the dataset's own license. | P0 | RELEASE-01 |
| NFR-05.2 | Start from a clean clone with the README commands, natively or with Docker Compose. | P0 | FT-04 |
| NFR-05.3 | Run the automated tests in CI on each push. | P1 | RELEASE-01 |
| NFR-05.4 | Keep credentials, personal details and the raw dataset out of the repository. | P0 | RELEASE-01 |

## Out of scope

| Not in this release | What the agent does when asked |
|---|---|
| Refunds, costs, margins, traffic and conversion from product views | Asks for clarification and states that the data is not in Olist (FR-09.2). |
| Current inventory and replenishment quantities | Asks for clarification. The product sales outlook skill reports historical unit sales only. |
| Causal claims about why ratings or sales changed | Reports an association and its limits (FR-02.7). |
| Changing store data, prices or orders, and sending messages | Rejects the request (FR-09.4). |
| Unrestricted SQL or code execution | Rejects anything outside the reporting views (NFR-01). |
| Multi-user hosting and permissions | Not supported. The service accepts local requests only (NFR-04). |
| Training on review text, retrieval-augmented generation and multi-agent orchestration | Not built. |

## Implementation and test decisions

Put delivered item revenue beside the purchase period, currency and freight definition on the overview. A user can check it in the workbench by asking “What is total item revenue?” Place the investigation link beside the review sample so users can compare the two delivery groups. Put copyable SQL first in the evidence panel.

Keep data import, metrics, model adapter, controller, execution, statistics, evidence, evaluation and UI separately testable. Aggregate items and payments independently. Use one eligible review per order for inference and calculate statistics in code. React and FastAPI support the custom workbench. Test monetary totals with hand-counted fixtures, guard behavior with an immutable snapshot, inference with known contingency tables, and the complete path through recorded evidence. A controlled HTTP provider verifies the integration contract. Model accuracy needs an actual model run. [Design review](design/specs/2026-11-19-ecommerce-agent-design.md) · [Acceptance cases](acceptance.md)

The project tracks real-data verification and real-model evaluation separately. The November 20 release added the nine skills and moved the data reference and delivery comparison into Ask. Its decisions are recorded in the [release plan](design/plans/2026-11-20-analysis-skills.md).
