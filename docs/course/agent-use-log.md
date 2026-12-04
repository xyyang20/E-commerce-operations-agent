# Agent-use log

DSC 200 · Milestone 3 · E-commerce Operations Agent

Two kinds of AI were involved in this project. One is an AI coding assistant that we used while developing. The other is the language model inside the product, which plans each question. This log covers both, by area of work, and then lists the cases where one of them was wrong.

## What we used AI for

| Area | Who | Used for | How we checked it |
|---|---|---|---|
| Data | Xiaoying Yang | Import and cleaning code for the Olist CSVs, the reporting views and the import checks (types, keys, review scores, orphan rows) | Recomputed order, revenue and review counts in a separate pass over the raw CSVs and compared them with the database |
| Agent and interface | Kaiqiao Hu, Yue Gao | The plan schema, SQL compiler, analysis skills and the React workbench; renaming the skills for marketplace operators; the fix for causal questions | Unit tests on small fixtures with hand-counted answers. Turned down the first set of skill names and approved the second. Looked at each page in a browser |
| Testing | Yiru Chen | Drafting test questions and the reference SQL for them; summarising failures into a root-cause report | Every reference query was run on the raw CSVs. The application saves each run, so a failing case can be replayed from its run ID |
| M3 documents and measurements | Yue Gao | The spec-change list, the scaling script, the benchmark runs, drafts of the report and this log | Checked each row of the change list against the M2 PDF and the git history. Reproduced the failing scale by hand in DuckDB. Traced every number to a report file |

The language model inside the product was tested as a subject, not trusted as a tool: a small local model (Qwen2.5-1.5B) for skill routing and a hosted model (`deepseek-flash`) for the 55-question benchmark and the 57-question suite. We did not use AI for the Reflection section of the course brief or for the peer evaluations.

## When the agent was wrong

### The model inside the product

**January ended on the 31st.** For a question about January, the model's plan gave the 31st as the end date, but our compiler treats end dates as exclusive, so the last day was dropped. The SQL ran and the number looked reasonable. We saw it when we wrote the plan out step by step for the sequence diagram in the M2 spec. The spec now states that every end date is exclusive.

**It chose a skill that did not fit the question.** In the first round of the 57-question suite only 11 passed. In many of the failures the model had picked a fixed skill from its description and the skill ignored a condition in the question. One question asked for products with at least 100 rated orders, and the answer included a product with 56. We found these by comparing every table with our own SQL over the raw CSVs. Skills now check the question's conditions before they run, and 56 of 57 match.

<!-- page -->

**It wrote its own definitions.** When the model writes SQL directly, it answered 41 of 50 benchmark questions correctly. Most misses were review questions where it made up its own meaning of "late" or "negative". The SQL ran without error, so only the reference query showed the difference. This is why the product uses a typed plan.

**It answered a causal question.** "What caused buyer anxiety in 2018?" was sent to the negative review diagnosis skill, which reported counts as if they were an explanation. The benchmark flagged it because the expected status was not `ok`. We added a wording check and a test.

### The coding assistant

**It said a document contained something it did not.** While we were checking the instructor's M2 feedback, the assistant said the Newcombe–Wilson interval and Fisher's exact test were in the current brief. A search of the file showed they were only in the M2 PDF. Later, its first draft of the spec-change list got three rows wrong in the same way, for example saying that FT-01 in M2 gave no input when it did. We caught those by comparing each row with the extracted text of the PDF.

**The scaling script assumed every query would succeed.** The first version expected ten rows from the sales question and crashed at 10× the data. Running the same SQL directly with the worker's settings gave an out-of-memory error at 128 MB and a normal result at 256 MB. The script now records the failure as a result, and the report says the memory budget is not met at 7× and 10×.

**It changed the wrong copy of the repository.** Two copies were on the same laptop. The assistant renamed the skills in the older one, and the running app still showed the old names. `git remote -v` showed which copy it had edited.

The mistakes we could not see by running the code were the hard ones: SQL that runs but uses the wrong definition, and statements about what a document says. For the first we keep reference queries written by hand. For the second we ask for the file and line.
