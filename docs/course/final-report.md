# E-commerce Operations Agent · Final report

DSC 200 · Milestone 3 · December 4, 2026 · Xiaoying Yang, Kaiqiao Hu, Yue Gao, Yiru Chen
Repository: https://github.com/xyyang20/E-commerce-operations-agent

## What it is

Commerce Lens lets a marketplace operations team ask sales and delivery questions about the Olist marketplace (99,441 orders, 3,095 sellers, 2016–2018) in English or Chinese. A language model turns the question into a typed plan. Fixed code compiles the plan into SQL, runs it in a read-only worker, writes the answer from a template and stores the query as evidence. The model sees the question and the schema, never the data.

## How we know the result is correct

Each acceptance criterion from the Milestone 2 spec has a check that someone else can rerun. Details are in the [verification record](../verification.md).

| Criterion | Evidence | Result |
|---|---|---|
| FR-01 Sales answers match the definitions | 15 reconciliation cases recompute each figure from the raw CSVs; 57-question acceptance suite against independent references | 15 of 15; 56 of 57 |
| FR-02 Delivery comparison with inference | Hand-counted fixture plus the Olist contingency table: 54.07% of late orders and 9.22% of on-time orders have a negative review, a gap of 44.84 points, chi-square p < 0.001 | Matches the independent count |
| FR-03 Every run can be retrieved with its SQL | API and browser tests fetch a run by ID and compare the SQL, filters and snapshot | Pass |
| FR-09 Never guess (added after M2) | Named questions in FT-03 for clarification, empty period and rejection | Pass; 5 of 5 unanswerable benchmark questions get a clarification |
| NFR-01 No writes, no outside reads | `DROP`, `UPDATE`, `COPY`, `ATTACH` and `read_csv` are rejected and the database hash is unchanged | 0 accepted |
| NFR-02 ≥ 90% accuracy and ≥ 95% SQL success with a real model | 55-question benchmark on `deepseek-flash` | Full plan: 50 of 50 answerable, 100% SQL success |
| NFR-03 SQL p95 under 2 s, 1,000 rows, 128 MB | 50 reference queries; scaling run from 1× to 20× | p95 16.68 ms; memory limit fails at 7× and 10× |

The automated suite has 84 backend and 11 frontend tests and runs in GitHub Actions together with a container build. The tests check values, not only that the code runs: revenue totals to the cent, the interval and both tests on hand-counted tables, empty and constant groups, timeout recovery and the row cap. The import checks the input data before anything is published: column types, missing and duplicate keys, review scores outside 1–5, and orphan foreign keys. A bad file leaves the previous snapshot in place.

## Trade-offs

**A typed plan instead of model-written SQL.** We ran the same 55 questions both ways on the same model and worker. Direct SQL answered 41 of 50 answerable questions (41 to 43 across four runs); the typed plan answered 50 of 50 every time. Most direct misses were review questions where the model invented its own definition of "late" or "negative", and its SQL still ran, so nothing signalled the error. With a plan, the definition lives in one compiler that we can test. The cost is coverage: the plan can express only what we built, and it used 2.7 times the tokens (136,183 against 50,394) because the prompt carries the catalog.

**Templates instead of a second model call for the answer.** The sentence the operator reads is produced by Python from the result rows. It cannot state a number that is not in the table, it costs nothing and it adds no latency. The cost is stiff wording, and each new answer shape needs a template in two languages.

**Ask instead of assume.** Where the M2 spec left a definition open (delivery cutoff, ranking size, seller attribution), the agent returns a clarification that names the missing choice. This is slower for the operator than a default, but a wrong default looks exactly like a right answer.

## Scaling

We replicated the transactional tables up to 20 times (1.99 million orders, a 477 MB database) and timed the real pipeline on an Apple M5 laptop with 16 GB.

| Orders | Import | Sales ranking | Delivery comparison | Seller scorecard |
|---|---|---|---|---|
| 99,441 (1×) | 0.55 s | 76 ms | 49 ms | 346 ms |
| 497,205 (5×) | 2.43 s | 155 ms | 112 ms | 442 ms |
| 994,410 (10×) | 5.07 s | out of memory | 206 ms | 836 ms |
| 1,988,820 (20×) | 11.42 s | 834 ms | 414 ms | 1,795 ms |

Every step grows about linearly with orders. The 2 s time budget is met for every step that completes. The 128 MB memory budget is not met: at 7× and 10× the category ranking runs out of memory in the worker, which is not allowed to spill to disk. The same query takes 179 ms with 256 MB. The agent reports an error and returns no partial figure. The seller scorecard is the slowest step and would be the first to pass 2 s. With a real model, the model call dominates: median 1.7 s end to end against tens of milliseconds for SQL.

## Limits

- **Causal questions are caught by wording, not by meaning.** In the first benchmark run, "What caused buyer anxiety in 2018?" was routed to the negative review diagnosis skill and answered descriptively. We added a check and a test, and the rerun returns a clarification. The check looks for causal words in English and Chinese, so a causal question phrased without them can still reach a descriptive skill.
- **We changed three benchmark labels.** The benchmark expected `rejected` for a pricing, a causal and a margin question; FR-09 says missing data gets a clarification, so the labels now say that. With the old labels the full plan scores 52 of 55, with the new ones 55 of 55.
- **One acceptance question is unstable.** ASK-24 returned 15 of 16 reference sellers in the final regression because the model chose a skill with a different eligibility rule.
- **The memory limit holds to about 5× the current data**, as measured above.
- **One model, one run.** The benchmark was run once on one provider. Human review of the benchmark answers is not done.
- **The data ends in 2018** and has no costs, traffic or inventory, so the agent cannot answer margin or stock questions and says so.
- The service is single-user and accepts local requests only.

## Why we think it is done

The six requirements chosen for grading in M2 and the one added since each have a rerunnable check, and the numeric targets we set in M2 are met on a real model. The changes to the spec are listed with reasons in [spec-changes.md](../spec-changes.md). What is not met is stated above with its measurement. A new user can install it from the README with pinned Python and npm lock files or with Docker, and the same checks run in CI.
