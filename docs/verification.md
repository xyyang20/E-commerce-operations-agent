# Verification record

The November 19, 2026 engineering check-in ran locally on an Apple M4 (10 cores, 16 GB) with Python 3.11, Node.js 22 and Chromium/Chrome. That check-in recorded **17 passing backend and integration tests**. A separate acceptance suite subsequently passed **15 of 15** cases against version 2 of the Brazilian E-Commerce Public Dataset by Olist. The figures below retain their original test conditions. [Olist acceptance report](../evaluation/kaggle_olist/verified/REPORT.md) · [CI runs by commit](https://github.com/xyyang20/E-commerce-operations-agent/actions)

## Model-planned skills · v1.1.1

Qwen2.5-1.5B-Instruct ran through the production Chat Completions adapter against Olist v2. The suite passed 24 of 26 end-to-end cases. Nine original free-form questions and all nine selected skills passed. Two additional free-form requests returned invalid plans after one repair. Four separate requests supplied by a Codex session through a local relay matched the expected outcomes. The application regression suite passed 45 tests and the fresh Olist v2 acceptance suite passed all 15. [Model test report](../evaluation/skill_checks/MODEL-REPORT.md)

## Version 1.1 acceptance · November 20, 2026

| Check | Result |
|---|---|
| Regression and integration | 38 tests passed, including eligibility, multiple-review attribution, Portuguese cues, empty periods, model routing and skill history. |
| Original Olist end-to-end suite | 15 cases passed against a fresh v2 import. |
| Skill execution and evidence | All nine English procedures returned an operating conclusion. Replaying each query reproduced every result field and row. |
| Independent CSV oracle | All 784 seller ranks, scores, components and denominators matched. The top 20 product rows and the overall population of 92,673 rated orders matched. |
| Browser acceptance | Headless Chrome at 390, 768 and 1,440 pixels. Ran nine skills, checked both lateness definitions, data reference and previous bookmarks. Compared the full ranking export to the API, paged to the final sellers, and selected an individual product for its three-point trend and next action. |
| Build and model coverage | Built the production React bundle and started the native service. A local provider fixture tested skill routing and rejected unsupported restrictions. A live provider evaluation remains pending. |

[Run the skill checks](../evaluation/skill_checks/REPORT.md) · [Independent ranking oracle](../evaluation/skill_checks/merchant_oracle.py) · [Desktop skill directory](images/analysis-skills.png) · [Merchant result](images/merchant-ranking.png)

## 57-question natural-language suite · November 23, 2026

| Round | Check | Result |
|---|---|---|
| First round, before remediation | 57 questions submitted in a real browser. A reviewer judged each response against the full acceptance criteria. | 11 passed, 45 failed and 1 needs clarification. |
| API regression, after remediation | The same 57 questions through the HTTP API. Status, scope and figures were compared automatically with the independent CSV reference. | 56 of 57 match. |

The two rounds apply different checks, so the figures are not directly comparable. In the final regression ASK-24 returned 15 of 16 sellers; it matched in two other runs. ASK-15 matches under one of two open definitions. The regression predates the last edits to four source files and has not been rerun on the current code. [First-round report](../evaluation/reports/acceptance-test-report.md) · [Per-case regression results](../evaluation/reports/remediation-regression-results.md)

## Olist data and independent checks

The acceptance suite counted CSV records and recorded SHA-256 hashes, sizes and usage for nine source files. DuckDB imported seven business tables and the English category translation. The geolocation file has 1,000,163 records and is included only in the download audit. The analytical snapshot is `a0fc02b4ba5e65b648f23d3e6171549b0e2b34f7950f34ed65e617a5ab042840`. One observed build took approximately 0.7 seconds, excluding download. [Source manifest](../evaluation/kaggle_olist/verified/manifest.json)

The source contains 99,441 orders, 112,650 item lines, 103,886 payment records and 99,224 review records. Its purchase dates run from September 2016 to October 2018. An independent Python pass over the CSVs using decimal arithmetic confirmed **96,478 delivered orders**, **BRL 13,221,498.11** in delivered item revenue and **BRL 137.04** average order value. Cross-checks also covered payment totals and both contingency tables.

| Late-delivery definition | Negative / late orders | Negative / on-time orders |
|---|---:|---:|
| Actual timestamp after estimated timestamp | 4,142 / 7,661 | 8,130 / 88,163 |
| Actual local date after estimated date | 3,983 / 6,381 | 8,289 / 89,443 |

The analysis excluded 2,963 undelivered orders, then eight with missing delivery times, then 646 without valid reviews. Of the 95,824 eligible orders, 525 had multiple eligible reviews. Using timestamps, the late group's negative-review rate exceeded the on-time group's by **44.84 percentage points**. The 95% Newcombe-Wilson interval was **43.71 to 45.97 points**, with Pearson p < 0.001. The comparison measures an association among reviewed orders. It does not identify a causal effect.

## Requirements and observed behavior

| Item | Evidence at the engineering check-in |
|---|---|
| FR-01 · Sales | The 2018 category leader was `health_beauty` at BRL 755,724.50. The January 2017 delivered count was 750. Checks covered API results, chart, table and copied SQL. |
| FR-02 · Investigation | Known samples covered the risk difference, interval, both tests, empty groups and constant outcomes. The independent source-data check confirmed the counts above. |
| FR-03 · Evidence | Browser checks exercised executed SQL, filters, metric definitions, snapshot, run ID, history retrieval and JSON download. |
| NFR-01 · Execution | The supplied suite verified syntax-tree limits, read-only access, external-access rejection, timeout cleanup and a subsequent successful query. |
| NFR-02 · Reproducibility | Identical imports, preservation of a working snapshot after an invalid import, reference SQL execution, locked dependencies and clean-clone startup were checked. The live-model targets were met on December 3, 2026 (see below). |
| NFR-03 · Performance and UI | Running each of 50 distinct reference queries once gave a local SQL p95 of 16.68 ms. This timing measures the stated machine and queries. Browser checks covered six routes at 320, 390, 768 and 1,440 px and at 200% zoom, including overflow, script errors, query, copy, export and investigation. |
| Model interface | A controlled HTTP provider exercised response shape, error mapping, repair count, usage and cost handling. The real provider run is reported below. |

## Benchmark interpretation

The benchmark has ten questions each on filters, multi-table semantics, aggregation/ranking, time series and review/delivery, plus five expected clarification or rejection cases. All 50 independent reference SQL queries executed on the Olist snapshot. The reference run provides expected results and timing.

The original offline parser passed **11 of 55** questions overall and **9 of 50** answerable questions. The remaining questions often reached clarification. The numbers describe the offline parser and the recorded question set. Real-model results are in the next section.

## Where each selected test runs

The spec selects three unit tests and three functional tests. The unit tests are single pytest functions. The functional tests are flows through the workbench, so each has an automated API-level check that runs in CI and a browser or real-data run that is done by hand.

| Spec test | Automated check (runs in CI) | Also exercised by |
|---|---|---|
| UT-01 Totals across items and payments | `tests/test_warehouse.py::test_amounts_idempotence_atomic_error` | 15 Olist reconciliation cases |
| UT-02 SQL boundary | `tests/test_query_guard.py::test_ut02_allowed_query_and_rejection_preserve_database` | |
| UT-03 Known difference in negative-review rates | `tests/test_warehouse.py::test_review_selection_statistics_and_sensitivity`, `test_sparse_and_constant_tables` | Olist contingency table |
| FT-01 Category ranking traced to its source | `tests/test_agent.py::test_demo_sales_period_and_unknown` (the top-10 question, table, chart, filters, SQL re-executed); `tests/test_workbench.py::test_answer_matches_dashboard_and_persisted_evidence` (answer, SQL, snapshot, run retrieval) | `scripts/browser_smoke.py` asks the top-10 question, switches to the table, copies SQL and exports; Olist cases check the ranking |
| FT-02 Both lateness definitions | `tests/test_workbench.py::test_research_endpoint_with_filters_and_sample_accounting`; day and timestamp grains in `test_review_selection_statistics_and_sensitivity` | `scripts/browser_smoke.py` runs the investigation |
| FT-03 Recovery after an unsuccessful request | `tests/test_agent.py`: `test_demo_sales_period_and_unknown`, `test_model_rejection_errors_and_repair_budget`, `test_provider_timeout_classification`, `test_causal_question_is_not_answered_by_a_descriptive_skill`, `test_model_ambiguity_and_outside_snapshot_have_distinct_reasons`; `tests/test_query_guard.py::test_worker_timeout_recovery_and_truncation` | 5 unanswerable benchmark questions on a real model |

CI runs on the synthetic fixture. The browser script, the Olist cases and the real-model benchmark need a running workbench, the dataset or a provider, and are run locally.

## Real-model benchmark · December 3, 2026

`python -m commerce.cli evaluate --mode model` ran all 55 questions twice against Olist v2 (snapshot `a0fc02b4ba5e`) with `deepseek-flash` through the production adapter: once asking the model for SQL (direct) and once asking for a typed plan (full). Both paths share the same read-only worker and limits. [Report](../evaluation/reports/model-benchmark/report.json) · [Per-question results](../evaluation/reports/model-benchmark/results.csv)

| Measure | Direct SQL | Full plan | NFR-02 target |
|---|---|---|---|
| Answerable questions correct (50) | 41 (82%) | 50 (100%) | ≥ 90% |
| SQL that executed | 48 of 50 (96%) | 50 of 50 (100%) | ≥ 95% |
| Unanswerable questions with the expected status (5) | 0 | 5 | not set |
| All questions (55) | 41 (75%) | 55 (100%) | not set |
| Median / p95 end-to-end latency | 2.6 s / 4.0 s | 1.7 s / 4.0 s | not set |
| Tokens for the run | 50,394 | 136,183 | not set |

The full plan meets both NFR-02 targets. Direct SQL misses the accuracy target. Seven of its nine wrong answers returned rows that differ from the reference, six of them on review questions where the model wrote its own definition of a late order or a negative review; that SQL ran, so nothing signalled the error. On the five unanswerable questions direct SQL ended in an error every time, and the full plan returned a clarification that names what is missing. The model latency is outside the 2 s SQL budget of NFR-03, which covers local execution only.

**Run history.** The benchmark was run four times on December 3 with the same model and snapshot. The table is the last run. The full plan answered 50 of 50 answerable questions in every run; direct SQL answered 42, 42, 43 and 41.

1. *First run.* The full plan answered "What caused buyer anxiety in 2018?" (Q52): the model routed the causal question to the negative review diagnosis skill, which returned descriptive counts with status `ok`. A wording check now returns `clarification_required` with the reason `causal_claim_unavailable` before any skill or query runs, and `tests/test_agent.py::test_causal_question_is_not_answered_by_a_descriptive_skill` covers it in English and Chinese.
2. *After the fix, original labels.* Full plan 52 of 55. No unanswerable question received a number, but Q51 (pricing recommendation), Q52 (cause) and Q54 (margin) ended in `clarification_required` where the benchmark file expected `rejected`.
3. *Labels aligned with FR-09.* The benchmark predates FR-09 and used `rejected` for everything the agent should not answer. FR-09.2 requires a clarification that names the missing data and FR-09.4 reserves rejection for writes and outside reads, so the three labels were changed to `clarification_required` ([spec change 15](spec-changes.md)). Full plan 55 of 55. Rejection itself is tested by UT-02 and FT-03 with named inputs, not by this benchmark.

## Scaling · December 3, 2026

`python scripts/scaling_benchmark.py <olist-csv-dir> --factors 1 2 5 7 10 20` replicates orders, customers, items, payments and reviews N times with new IDs, keeps the 3,095 sellers and the product catalog fixed, imports each copy through the normal pipeline and reports the median of five runs per step. No model is called. Machine: Apple M5, 16 GB, macOS 26.6. [Results](../evaluation/reports/scaling/results.json)

| Orders | Database | Import | Sales ranking | Delivery comparison | Seller scorecard | Repurchase |
|---|---|---|---|---|---|---|
| 99,441 (1×) | 28 MB | 0.55 s | 76 ms | 49 ms | 346 ms | 82 ms |
| 198,882 (2×) | 53 MB | 0.98 s | 99 ms | 73 ms | 459 ms | 136 ms |
| 497,205 (5×) | 124 MB | 2.43 s | 155 ms | 112 ms | 442 ms | 287 ms |
| 696,087 (7×) | 171 MB | 3.55 s | **out of memory** | 156 ms | 612 ms | 378 ms |
| 994,410 (10×) | 243 MB | 5.07 s | **out of memory** | 206 ms | 836 ms | 545 ms |
| 1,988,820 (20×) | 477 MB | 11.42 s | 834 ms | 414 ms | 1,795 ms | 1,614 ms |

Import and every step grow about linearly with the number of orders. The 2 s time budget holds for every step that completes, up to 20×. The memory budget does not: free-form questions run in the worker with a 128 MB limit and no spill to disk, and the category ranking exceeds it at 7× and 10× (DuckDB reports `failed to pin block ... 121.9 MiB/122.0 MiB used`). The same query at 10× completes in 179 ms with 256 MB. It completes at 20× under 128 MB, so the failure depends on the plan DuckDB chooses and not only on size; we did not investigate further. The agent returns an error status in this case and does not return a partial number. The seller scorecard is the slowest step and would pass 2 s shortly after 20×.

## Reproduction

Run the following from the repository root with the documented dependencies installed.

```sh
python -m pytest -q
python -m pytest -q evaluation/kaggle_olist/cases.py --olist-version 2
python scripts/browser_smoke.py http://127.0.0.1:8731
python -m commerce.cli evaluate --mode model
```

The browser check requires a running workbench, Playwright and Chromium. The last command requires configured model access. The original clean-clone startup check installed locked Python and npm dependencies, built the UI, generated 3,116 synthetic orders and served the workbench. The current course workflow imports Olist v2 with `python -m commerce.cli olist`. It keeps Kaggle CSVs, credentials and personal history outside the published source. [Operator guide](operator-guide.md) · [Four-page project update](course/project-update.pdf)
