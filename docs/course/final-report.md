# Final Report: Commerce Lens

DSC 200 · Milestone 3 · E-commerce Operations Agent · Xiaoying Yang, Kaiqiao Hu, Yue Gao, Yiru Chen

## Project Overview

Commerce Lens answers sales and delivery questions about the Olist marketplace (99,441 orders, 3,095 sellers, 2016–2018) for a marketplace operations team, in English or Chinese. A language model turns the question into a typed plan. Our code compiles the plan into SQL, runs it in a read-only worker and saves the query with the run. The model receives the question and the schema but no rows. Code: github.com/xyyang20/E-commerce-operations-agent

## Correctness Evidence

Each of the nine graded requirements has a check that can be rerun from the README. They are listed in the priority order of the final spec. The full record is in `docs/verification.md`.

| Requirement | Check | Result |
|---|---|---|
| FR-01 Sales answers | 15 cases recomputed from the raw CSVs; 57 natural-language questions compared with our own SQL | 15 of 15; 56 of 57 |
| NFR-01 Read-only | `DROP`, `UPDATE`, `COPY`, `ATTACH` and `read_csv` statements | All rejected, database hash unchanged |
| FR-03 Evidence | API and browser tests fetch a run by ID and compare SQL, filters and snapshot | Pass |
| FR-09a Clarification | "Which product has been selling best recently?" in FT-03; 5 unanswerable benchmark questions | Pass; 5 of 5 get a clarification |
| FR-09b Insufficient data | "What was the item revenue in January 2025?" in FT-03 | Pass; `insufficient_data`, no zero |
| FR-09c Rejection | "Delete all orders from 2017." in FT-03 | Pass; `rejected`, no query runs |
| FR-02 Delivery comparison | Hand-counted fixture and the Olist table: 54.07% of late and 9.22% of on-time orders have a negative review (44.84 points, chi-square p < 0.001) | Matches the count from the CSVs |
| NFR-02 Accuracy | 55-question benchmark on `deepseek-flash` | 50 of 50 answerable, 100% SQL success |
| NFR-03 Performance | 50 reference queries; scaling run from 1× to 20× | p95 16.68 ms; memory limit fails at 7× and 10× |

**Automated tests.** 85 backend and 11 frontend tests run in GitHub Actions with a container build. They compare values: revenue to the cent, the interval and both significance tests on hand-counted tables, empty and constant groups, timeout recovery and the 1,000-row cap.

**Data checks.** The import checks column types, missing and duplicate keys, review scores outside 1–5 and orphan foreign keys before it replaces the current snapshot. A bad file leaves the old snapshot in place.

## Design Trade-offs

**Typed plan or model-written SQL.** We ran the 55 benchmark questions both ways on the same model. Model-written SQL answered 41 of the 50 answerable questions (41 to 43 over four runs); the typed plan answered 50 of 50 in all four. Most direct misses were review questions where the model made up its own definition of "late" or "negative". That SQL ran without error, so we would not have noticed without the reference. The plan covers only what we built, and it used 2.7 times the tokens (136,183 against 50,394).

**Template answers.** The sentence shown to the operator is built in Python from the result rows, so it can only contain numbers that are in the table, and there is no second model call. The wording is stiff, and each new kind of answer needs a template in both languages.

<!-- page -->

**Asking when a definition is open.** Our M2 spec left some definitions open (delivery cutoff, ranking size, seller attribution). The agent asks which one the operator means. A default would be faster, but the operator could not tell when it was the wrong one.

## Scaling

We copied the order, customer, item, payment and review tables up to 20 times (1.99 million orders, 477 MB) and timed the import and four analysis steps on an Apple M5 laptop with 16 GB. Each time is the median of five runs.

| Orders | Import | Sales ranking | Delivery comparison | Seller scorecard |
|---|---|---|---|---|
| 99,441 (1×) | 0.55 s | 76 ms | 49 ms | 346 ms |
| 497,205 (5×) | 2.43 s | 155 ms | 112 ms | 442 ms |
| 994,410 (10×) | 5.07 s | out of memory | 206 ms | 836 ms |
| 1,988,820 (20×) | 11.42 s | 834 ms | 414 ms | 1,795 ms |

**Time.** Times grow roughly in proportion to the number of orders, and every step that finishes is inside our 2 s budget. The seller scorecard is the slowest step and is close to 2 s at 20×.

**Memory.** At 7× and 10× the category ranking runs out of memory in the worker, which has 128 MB and may not spill to disk. The same query takes 179 ms with 256 MB. When this happens the agent returns an error and no number.

**Model latency.** With a real model the median question took 1.7 s end to end. The SQL part is tens of milliseconds.

## Limitations

**Causal questions are caught by a word match.** In our first benchmark run the agent answered "What caused buyer anxiety in 2018?" with review counts. We added a check and a test, and the question now gets a clarification. A causal question that avoids words like "cause" could still get through.

**Three benchmark labels changed.** The benchmark expected `rejected` for a pricing question, a causal question and a margin question. FR-09a says a question the data cannot answer gets a clarification, so we relabelled them. The full plan scores 52 of 55 with the old labels and 55 of 55 with the new ones.

**One unstable question.** ASK-24 returned 15 of the 16 reference sellers in the final regression because the model picked a skill with a different eligibility rule.

**Data and deployment.** The memory limit holds to about 5× the current data. Olist ends in 2018 and has no costs, traffic or inventory, so margin and stock questions get a clarification. The service is for one user on the local machine.

## Completion

The six requirements we picked for grading in M2, and the three FR-09 requirements we added afterwards, each have a check that can be rerun, and the two numeric targets from M2 are met on a real model. Where we did not meet the spec (memory above 5×) we have the measurement. The changes to the spec are in `docs/spec-changes.md` with the reason for each. The README installs from pinned Python and npm lock files or from Docker, and CI runs the same checks.
