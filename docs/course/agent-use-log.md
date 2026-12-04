# Agent-use log

DSC 200 · Milestone 3 · E-commerce Operations Agent

We used an AI coding agent during development. Separately, the product has a language model inside it that plans each question. This log covers what we contributed and what the agent did in each area, and the cases where either AI was wrong.

## Our contribution and the agent's

| Area | Our contribution | AI assistance | Verification |
|---|---|---|---|
| Data | Chose the Kaggle Olist v2 dataset. Settled the business definitions after getting some wrong at first: revenue is item price without freight, dates filter on purchase time, end dates are exclusive | Wrote the import, the reporting views and the import checks to those definitions | Order, revenue and review counts compared with a separate pass over the raw CSVs |
| Agent | Reviewed the agent's comparison of three architectures and selected React, FastAPI and DuckDB with one controller. Chose a provider-neutral model interface. Required that skills run through the model. Decided how causal and unanswerable questions should be handled | Wrote the plan schema, SQL compiler, read-only worker and the skills | Tests on small fixtures with known answers; 55-question benchmark against reference SQL |
| Interface | Asked for a web workbench for the demo, and for a redesign after a user said the first page looked machine-made. Had two menus folded into the question page. Named the skills for marketplace operators | Implemented the React pages | Each page opened in a browser at phone, tablet and desktop widths |
| Testing | Asked for about 15 test cases on the real dataset with a report. Asked 57 business questions in Chinese with a live model | Wrote test code and reference queries; grouped the failures by cause | Expected values never come from the application. Failed cases stay in the reports |
| M3 work | Decided what to measure and what to fix: the real-model benchmark, scaling up to 20×, the causal-question fix, aligning three benchmark labels with FR-09 | Wrote the scaling script, ran the benchmarks, drafted documents | The failing scale reproduced directly in DuckDB; each row of the change list checked against the M2 PDF |

**Why this architecture.** Of the three options, building on DB-GPT would have brought a larger runtime than a course project needs, and Streamlit would have limited the interface and tied it to the backend. React, FastAPI and DuckDB keep the interface, the agent logic and the data apart, and run on one laptop.

**Why a typed plan.** It keeps the business definitions in one place that can be tested. If the model writes SQL, each answer can carry its own definition of "late" or "negative". The benchmark later confirmed this: 41 of 50 with model-written SQL, 50 of 50 with the plan.

We did not use AI for the Reflection section of the course brief or for the peer evaluations.

<!-- page -->

## When the AI was wrong

### The coding agent

**The first demo had no web page.** We asked for a recording of a test case and got a video of a terminal. We asked where the front end was. The agent had built one but recorded the run without it. We had the recording redone through the browser.

**The demo was not calling a model.** We asked which model the agent was built on. The demo was running in an offline mode with fixed rules, and no model was configured. We had the README say so at the top and explain where to set the model.

**"Run skill" bypassed the model.** We asked for the skills to be tested with a real model. That showed the button ran the local analysis directly, even with a model configured. We required both paths to go through the model, and each run now records the model call.

**It said a document contained something it did not.** While we were checking the instructor's M2 feedback, the agent said the Newcombe–Wilson interval and Fisher's exact test were in the current brief. A search of the file showed they were only in the M2 PDF. Three rows in its first draft of the spec-change list were wrong in the same way, which came out when each row was compared with the text of the PDF.

**The scaling script assumed every query would succeed.** It crashed at 10× the data. The same SQL with the worker's settings ran out of memory at 128 MB and finished normally at 256 MB. The script now records the failure, and our report says the memory budget is not met at 7× and 10×.

### The model inside the product

**From 11 of 57 to 56 of 57.** In the first round of our 57-question suite only 11 answers passed. Every table was compared with SQL over the raw CSVs and the failures were sorted by cause. Two causes covered most of them. The plan could hold only one metric, one grouping and one filter per field, so the model answered a simpler question than the one asked. And the model picked a fixed skill from its description while the skill ignored a condition, for example returning a product with 56 rated orders when the question required at least 100. The plan was extended for the first cause, and each skill now checks the question's conditions for the second. After those changes 56 of 57 match. The remaining one returns 15 of 16 sellers in some runs.

**A small model wrapped its answer and misrouted a question.** In the skill test with a small local model (24 of 26 passed), it put valid JSON inside a Markdown code block and sent a coupon-uplift question to the price-and-volume skill. The parser now accepts the wrapped form. For uplift we chose a clarification, since Olist has no coupon records.

**It answered a causal question.** With the typed plan, the model once answered "What caused buyer anxiety in 2018?" with review counts. The benchmark flagged it because the expected status was not `ok`. We decided such questions get a clarification, and added a wording check and a test.
