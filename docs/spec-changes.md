# Changes to the spec since Milestone 2

The Milestone 2 spec is the submitted [project update PDF](course/project-update-spec.pdf). It is kept unchanged as the baseline. The final spec is the [five-page specification](course/final-spec.pdf), with the detailed requirements in the [PRD](PRD.md). This page lists every difference between the two and why it was made.

## Requirements

| # | Milestone 2 | Now | Reason |
|---|---|---|---|
| 1 | Requirements were listed without an order. | Each requirement has a rank and a priority. The graded order is FR-01, NFR-01, FR-03, FR-09a, FR-09b, FR-09c, FR-02, NFR-02, NFR-03. Each has an acceptance check with a named input and an expected result. | Instructor feedback on Milestone 2 asked for requirements ranked by priority. The rank also tells us what to protect first when time is short. |
| 2 | Clarification, empty results and rejections appeared only as states in the state diagram. | Each exit is a graded requirement. FR-09a: clarify when a choice is open, the data is absent or the question asks for a cause. FR-09b: return `insufficient_data` instead of zero for no rows. FR-09c: reject requests that change data or read outside the views. The PRD gives the detail as FR-09.1 to FR-09.7 with an example input each. | Instructor feedback asked for these exits to be testable requirements. In the first round of the 57-question acceptance suite, most failures were questions the agent answered when it should have asked or refused. |
| 3 | NFR-01 said "accept zero prohibited cases in the supplied suite". | NFR-01 and UT-02 name the statements: `DROP TABLE order_summary`, `UPDATE order_summary SET item_revenue = 0`, `COPY order_summary TO 'outside.csv'`, `ATTACH 'outside.duckdb' AS other`, and a `read_csv` of a marker file. | Instructor feedback: a test is verifiable only if its inputs are written down. "The supplied suite" did not say what was in it. |
| 4 | FR-02 required "the delivery comparison, inference and exclusions" without naming the inference. | FR-02 names the methods: a Newcombe–Wilson 95% interval and a significance test, with Fisher's exact test for small samples. | The methods were only in the "Definitions and rules" section of the Milestone 2 spec. Putting them in the requirement makes the check unambiguous. |

## Design

| # | Milestone 2 | Now | Reason |
|---|---|---|---|
| 5 | The typed plan had one metric, one grouping, a time window and state, category and delivery-group filters. | The plan adds an `analysis` intent with named operations and typed arguments, a cross-state filter, a delivery cutoff date, a combined timestamp-and-day grain, and a list of reasons for a clarification or rejection. | The first acceptance round matched 11 of 57 questions. The misses were questions the plan could not express, so the compiler silently answered a simpler question. After the extension the suite matches 56 of 57. |
| 6 | Open questions: delivery cutoff (Q15), ranking size (Q12, Q30), seller attribution (Q27), duration grain and percentile (Q38). | The agent does not pick a default for these. It returns `clarification_required` and names the missing choice (FR-09.1). | Any default we chose would be right for some operators and wrong for others, and a wrong default looks like a correct answer. Asking is the only behaviour we can test. |
| 7 | Scope was sales questions and the delivery and negative-review comparison. | Ten fixed analysis skills were added (nine backend procedures and the delivery comparison). Each skill checks the question's constraints before it runs. | Recurring operator questions (growth drivers, repurchase, seller scorecard, restock) need more than one query and a fixed method. A fixed procedure is repeatable and can be checked against a reference. |
| 8 | Skill names described the method, for example "Merchant scorecard". | Skill names describe the operator's task, for example "Seller service scorecard" and "Late delivery hotspots". The old names still work as aliases. | The users are marketplace operators. They choose a skill by the question they have, not by the technique. Only display names changed, so no result changed. |

| 13 | The user was described as "small online retailers". | The user is a marketplace operations team that monitors sales and delivery across many sellers. | Olist is a marketplace: the data covers 3,095 sellers, and the skills we added (seller scorecard, high-growth sellers, late delivery hotspots) compare sellers with each other. A single retailer would see only its own rows. The requirements did not change. |

## Tests and evidence

| # | Milestone 2 | Now | Reason |
|---|---|---|---|
| 9 | FT-01 and FT-03 described what to ask in general terms ("ask for the ten highest-revenue categories in 2018"). | FT-01 asks "Show the top 10 product categories by item revenue in 2018." FT-03 asks five named questions and states the expected status of each. | Same instructor feedback as change 3: concrete inputs and expected outputs. |
| 10 | FT-03 exercised an empty period, a prohibited request, a timeout and a result above 1,000 rows. | FT-03 exercises a clarification, an empty period, a prohibited request, a wrong API key and a model timeout, then a valid question. The query timeout and the 1,000-row cap moved to a unit test, `tests/test_query_guard.py::test_worker_timeout_recovery_and_truncation`. | The functional test now covers every way the agent can decline, which is what FR-09 grades. The worker limits do not depend on the model, so a unit test checks them faster and without a provider. |
| 11 | Accuracy evidence was planned as one 55-question benchmark comparing direct SQL with the full plan on a real model (NFR-02). | The benchmark was run as planned on `deepseek-flash` ([report](../evaluation/reports/model-benchmark/report.json)). A 57-question natural-language acceptance suite with independent CSV references and 15 reconciliation cases against the raw Olist files were added beside it. | The benchmark needs a provider and costs a model call per question, so it cannot run in CI. The acceptance suite and reconciliation cases check the same definitions without a provider. |
| 12 | The CI workflow ran on push and pull request only. | The workflow can also be started by hand (`workflow_dispatch`). | A maintainer can re-run the checks on `main` without making a commit. |

| 14 | The performance budget was checked only at the Olist size. | Import and four analysis steps are timed at 1× to 20× the order volume by `scripts/scaling_benchmark.py` ([results](../evaluation/reports/scaling/results.json)). | The M3 rubric asks how the main steps scale at a realistic size. The measurement showed the 128 MB worker limit, not the 2 s time budget, is what fails first. |

| 15 | The benchmark labelled three unanswerable questions as `rejected`: a pricing recommendation (Q51), a causal question (Q52) and a margin question (Q54). | The three are labelled `clarification_required`. `rejected` is kept for requests that change data or read outside the views, which UT-02 and FT-03 test with named inputs. | The benchmark was written before FR-09 existed and used one label for everything the agent should not answer. Once the instructor's feedback made us write the rules down, FR-09.2 says missing data gets a clarification that names what is missing, and the old labels contradicted it. The agent's behaviour did not change for Q51 and Q54. With the old labels the full plan scores 52 of 55; with the new ones 55 of 55. Both figures are in the verification record. |

## Not changed

The data model, the five reporting views, the sales, time and review definitions, the component and sequence diagrams, and the performance budget (p95 under 2 s, 15 s query deadline, 1,000 rows, one thread, 128 MB) are as in the Milestone 2 spec.
