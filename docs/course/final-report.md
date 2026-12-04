# E-commerce Operations Agent

DSC 200 · Final report · December 4, 2026 · Xiaoying Yang, Kaiqiao Hu, Yue Gao, Yiru Chen

Commerce Lens answers sales and delivery questions about the Olist marketplace (99,441 orders, 3,095 sellers, 2016–2018) for a marketplace operations team, in English or Chinese. A language model turns the question into a typed plan. Our code compiles the plan into SQL, runs it in a read-only worker, fills in an answer template and saves the query with the run. The model is sent the question and the schema but no rows. Code and all files cited here: github.com/xyyang20/E-commerce-operations-agent

## How we know the result is correct

Every acceptance criterion in our M2 spec has a check that can be rerun from the README. The full record is in `docs/verification.md`.

| Criterion | How we checked | Result |
|---|---|---|
| FR-01 Sales answers follow the metric definitions | 15 cases recomputed from the raw CSVs; 57 natural-language questions compared with our own SQL | 15 of 15; 56 of 57 |
| FR-02 Delivery comparison with inference | Hand-counted fixture and the Olist table: 54.07% of late and 9.22% of on-time orders have a negative review (44.84 points, chi-square p < 0.001) | Matches the count from the CSVs |
| FR-03 A run can be retrieved with its SQL | API and browser tests fetch a run by ID and compare SQL, filters and snapshot | Pass |
| FR-09 No guessing (added after M2) | FT-03 questions for clarification, empty period and rejection; 5 unanswerable benchmark questions | Pass; 5 of 5 get a clarification |
| NFR-01 No writes or outside reads | `DROP`, `UPDATE`, `COPY`, `ATTACH` and `read_csv` statements | All rejected, database hash unchanged |
| NFR-02 ≥ 90% accuracy, ≥ 95% SQL success on a real model | 55-question benchmark on `deepseek-flash` | 50 of 50 answerable, 100% SQL success |
| NFR-03 SQL p95 under 2 s, 128 MB worker | 50 reference queries; scaling run from 1× to 20× | p95 16.68 ms; memory limit fails at 7× and 10× |

There are 84 backend and 11 frontend tests, and GitHub Actions runs them with a container build. They compare values: revenue to the cent, the interval and both significance tests on hand-counted tables, empty and constant groups, timeout recovery, the 1,000-row cap. The import also checks the data before it replaces the current snapshot (column types, missing and duplicate keys, review scores outside 1–5, orphan foreign keys), and a bad file leaves the old snapshot in place.

## Trade-offs

### Typed plan or model-written SQL

We ran the 55 benchmark questions both ways on the same model and the same worker. With SQL written by the model, 41 of the 50 answerable questions were right (41 to 43 over four runs). With the typed plan it was 50 of 50 in all four. Most of the direct misses were review questions where the model made up its own definition of "late" or "negative". That SQL ran without error, so we would not have noticed without the reference. With a plan the definitions sit in one compiler that we test. We pay for it in two ways. The plan only covers what we built, and it used 2.7 times the tokens (136,183 against 50,394) because the prompt includes the metric catalog.

### Template answers

The sentence shown to the operator is built in Python from the result rows, so it can only contain numbers that are in the table, and there is no second model call to pay or wait for. The wording is stiff, and every new kind of answer needs a template in both languages.

<!-- page -->

### Asking when a definition is open

Our M2 spec left some definitions open (delivery cutoff, ranking size, seller attribution). For these the agent asks which one the operator means. A default would be faster, but the operator would have no way to tell when it was the wrong one.

## Scaling

We copied the order, customer, item, payment and review tables up to 20 times (1.99 million orders, 477 MB) and timed the normal import and four analysis steps on an Apple M5 laptop with 16 GB. Each time is the median of five runs.

| Orders | Import | Sales ranking | Delivery comparison | Seller scorecard |
|---|---|---|---|---|
| 99,441 (1×) | 0.55 s | 76 ms | 49 ms | 346 ms |
| 497,205 (5×) | 2.43 s | 155 ms | 112 ms | 442 ms |
| 994,410 (10×) | 5.07 s | out of memory | 206 ms | 836 ms |
| 1,988,820 (20×) | 11.42 s | 834 ms | 414 ms | 1,795 ms |

Times grow roughly in proportion to the number of orders, and every step that finishes is inside our 2 s budget. The memory budget is where we fall short. At 7× and 10× the category ranking runs out of memory in the worker, which has 128 MB and may not spill to disk. The same query takes 179 ms when we give it 256 MB. When this happens the agent returns an error and no number. The seller scorecard is the slowest step and is close to 2 s at 20×. Once a real model is involved its call takes most of the time: the median question took 1.7 s end to end, and the SQL part is tens of milliseconds.

## Limits

The check for causal questions is a word match. In our first benchmark run the agent answered "What caused buyer anxiety in 2018?" by running the negative review diagnosis skill and reporting its counts. We added a check and a test, and the question now gets a clarification. A causal question that avoids words like "cause" could still get through.

We changed three labels in the benchmark. It expected `rejected` for a pricing question, a causal question and a margin question. FR-09 says a question the data cannot answer gets a clarification, so we relabelled them. The full plan scores 52 of 55 with the old labels and 55 of 55 with the new ones.

One acceptance question, ASK-24, is not stable. In the final regression it returned 15 of the 16 reference sellers because the model picked a skill with a different eligibility rule.

The benchmark used one model from one provider, and nobody has reviewed its answers by hand. The memory limit holds to about 5× the current data. Olist ends in 2018 and has no costs, traffic or inventory, so margin and stock questions get a clarification. The service is for one user on the local machine.

## Why we consider it done

The six requirements we picked for grading in M2, and FR-09 which we added afterwards, each have a check that can be rerun, and the two numeric targets from M2 are met on a real model. Where we did not meet the spec (memory above 5×) we have the measurement. The changes to the spec are in `docs/spec-changes.md` with the reason for each. The README installs from pinned Python and npm lock files or from Docker, and CI runs the same checks.
