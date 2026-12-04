# Agent-use log

DSC 200 · Milestone 3 · E-commerce Operations Agent

Two kinds of AI were involved in this project. One is an AI coding assistant that we used while developing. The other is the language model inside the product, which plans each question. This log says what we decided ourselves, what we used AI for, and where the AI was wrong.

## What we decided ourselves

The design and the definitions were ours. The assistant wrote code to them, and where it proposed something we chose or rejected it.

- **Scope.** After the November 19 check-in we cut the proposal down to three outcomes: sales questions, the delivery and negative-review comparison, and a saved record behind every answer. Store actions, inventory and causal claims are out.
- **Technical framework.** We compared three options and chose React, FastAPI and DuckDB with a single controller over building on DB-GPT or a Streamlit prototype. The reasons are in `docs/design/specs/2026-11-19-ecommerce-agent-design.md`.
- **Agent design.** The model returns a typed plan and our compiler writes the SQL; answers come from templates and not from a second model call; queries run in a read-only worker with a time, row and memory limit; when a definition is open the agent asks. These are the trade-offs in the final report.
- **Business definitions.** Revenue is item price without freight. Dates filter on purchase time and the end date is exclusive. A negative review is 1–2 stars. Late delivery has two definitions and we report both. We got some of these wrong at first and changed them after checking against the CSVs.
- **What counts as correct.** We set the targets in the M2 spec, chose the 57 business questions to ask, and wrote the acceptance criteria that each answer is judged against.
- **Who the user is and what things are called.** We changed the user to a marketplace operations team and named the ten skills from that point of view.

## What we used AI for

| Area | Who | Used for | How we checked it |
|---|---|---|---|
| Data | Xiaoying Yang | Code for the Olist import, the reporting views and the import checks, written to the definitions above | Recomputed order, revenue and review counts in a separate pass over the raw CSVs and compared them with the database |
| Agent and interface | Kaiqiao Hu, Yue Gao | Implementing the plan schema, compiler, skills and React pages from the design; the fix for causal questions | Unit tests on small fixtures with hand-counted answers. Looked at each page in a browser |
| Testing | Yiru Chen | Reference SQL for the test questions; sorting the failures into a root-cause report | Every reference query was run on the raw CSVs. The application saves each run, so a failing case can be replayed from its run ID |
| M3 documents and measurements | Yue Gao | The spec-change list, the scaling script, the benchmark runs, drafts of the report and this log | Checked each row of the change list against the M2 PDF and the git history. Reproduced the failing scale by hand in DuckDB |

The model inside the product was tested as a subject: a small local model (Qwen2.5-1.5B) for skill routing and a hosted model (`deepseek-flash`) for the 55-question benchmark and the 57-question suite. We did not use AI for the Reflection section of the course brief or for the peer evaluations.

<!-- page -->

## When the agent was wrong

### The model inside the product

**January ended on the 31st.** For a question about January, the model's plan gave the 31st as the end date, but our compiler treats end dates as exclusive, so the last day was dropped. The SQL ran and the number looked reasonable. We saw it when we wrote the plan out step by step for the sequence diagram in the M2 spec. The spec now states that every end date is exclusive.

**It chose a skill that did not fit the question.** In the first round of the 57-question suite only 11 passed. In many of the failures the model had picked a fixed skill from its description and the skill ignored a condition in the question. One question asked for products with at least 100 rated orders, and the answer included a product with 56. We found these by comparing every table with our own SQL over the raw CSVs. Skills now check the question's conditions before they run, and 56 of 57 match.

**It wrote its own definitions.** When the model writes SQL directly, it answered 41 of 50 benchmark questions correctly. Most misses were review questions where it made up its own meaning of "late" or "negative". The SQL ran without error, so only the reference query showed the difference. This is why the product uses a typed plan.

**It answered a causal question.** "What caused buyer anxiety in 2018?" was sent to the negative review diagnosis skill, which reported counts as if they were an explanation. The benchmark flagged it because the expected status was not `ok`. We added a wording check and a test.

### The coding assistant

**It said a document contained something it did not.** While we were checking the instructor's M2 feedback, the assistant said the Newcombe–Wilson interval and Fisher's exact test were in the current brief. A search of the file showed they were only in the M2 PDF. Later, its first draft of the spec-change list got three rows wrong in the same way, for example saying that FT-01 in M2 gave no input when it did. We caught those by comparing each row with the extracted text of the PDF.

**The scaling script assumed every query would succeed.** The first version expected ten rows from the sales question and crashed at 10× the data. Running the same SQL directly with the worker's settings gave an out-of-memory error at 128 MB and a normal result at 256 MB. The script now records the failure as a result, and the report says the memory budget is not met at 7× and 10×.

**It changed the wrong copy of the repository.** Two copies were on the same laptop. The assistant renamed the skills in the older one, and the running app still showed the old names. `git remote -v` showed which copy it had edited.

The mistakes we could not see by running the code were the hard ones: SQL that runs but uses the wrong definition, and statements about what a document says. For the first we keep reference queries written by hand. For the second we ask for the file and line.
