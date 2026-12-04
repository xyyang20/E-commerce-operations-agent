# Agent-use log

DSC 200 · Milestone 3 · E-commerce Operations Agent

Two kinds of AI were involved in this project. One is an AI coding agent that we used while developing. The other is the language model inside the product, which plans each question. This log says what came from us, what the agent did, and where either AI was wrong. It is based on our saved conversations with the agent from November 19 to December 4.

## What came from us

- **The problem and the materials.** We gave the agent our proposal, the instructor's comments and the course rubric, and told it which parts of an earlier AI-written plan were only suggestions. We asked for a system other people could clone and run.
- **The dataset and how to prove the numbers.** We told it to use the Kaggle Olist dataset and asked for about 15 test cases on it, with a report.
- **The design approval.** The agent proposed React, FastAPI and DuckDB with a single controller, and compared it with building on DB-GPT and with Streamlit. We read the design and approved it before any code was written. We chose a generic OpenAI-compatible interface so that we could pick the model later.
- **What the product should analyse.** We picked the analysis directions that became the skills, asked for a seller score with a ranking that shows its basis and a written method, and asked for sales-trend analysis that ends in a decision. We asked for two menu items to be removed and folded into the question page.
- **Feedback on what it built.** A user told us the first page looked machine-made, and we had it redesigned around the sales figure and the review comparison. We turned down the first set of skill names. We changed the user to a marketplace operations team.
- **What to test.** We asked whether the skills really ran through the model, which is how one of the errors below was found.

## What the agent did

The areas follow our division of work: data (Xiaoying Yang), agent and interface (Kaiqiao Hu, Yue Gao), testing (Yiru Chen).

| Area | What the agent did | How it was checked |
|---|---|---|
| Data | Import of the Olist CSVs, reporting views, import checks | Order, revenue and review counts recomputed from the raw CSVs in a separate pass and compared with the database |
| Agent and interface | Plan schema, SQL compiler, read-only worker, nine skills, React workbench | Tests on small fixtures with known answers. Pages opened in a browser at phone, tablet and desktop widths |
| Testing | 15 Olist cases, the 55-question benchmark, the real-model skill tests, the 57-question suite | Expected values come from the raw CSVs, not from the application. Failures were kept in the reports |
| M3 work | Spec-change list, scaling script, benchmark runs, report drafts | Each row of the change list checked against the M2 PDF. The failing scale reproduced by hand in DuckDB |

We did not use AI for the Reflection section of the course brief or for the peer evaluations.

<!-- page -->

## When the AI was wrong

### The coding agent

**The first demo had no web page.** We asked for a recording of a test case and got a video of the command line. We asked where the front end was. It existed, but the recording had skipped it, and a second one was made through the browser.

**The demo was not calling a model.** We asked which model the agent was built on. It turned out the demo ran in an offline mode with fixed rules, and no model was configured. The README now says this at the top and explains where to set the model.

**"Run skill" bypassed the model.** When we asked for the skills to be tested with a real model, the agent found that the button ran the local analysis directly even with a model configured. Only free-form questions went through the model. This was fixed and both paths now record the model call.

**It said a document contained something it did not.** While checking the instructor's M2 feedback, it said the Newcombe–Wilson interval and Fisher's exact test were in the current brief. A search showed they were only in the M2 PDF. Its first draft of the spec-change list had three rows wrong in the same way. We caught them by comparing each row with the text of the PDF.

**The scaling script assumed every query would succeed.** It crashed at 10× the data. Running the same SQL with the worker's settings gave an out-of-memory error at 128 MB and a normal result at 256 MB. The script now records the failure, and the report says the memory budget is not met at 7× and 10×.

### The model inside the product

**A small model wrapped its answer and misrouted a question.** In the real-model skill test (24 of 26 passed), the model put valid JSON inside a Markdown code block, and it sent a question about coupon uplift to the price-and-volume skill. The parser now accepts the wrapped form, and uplift questions get a clarification because the data has no coupon records.

**It chose a skill that ignored part of the question.** In the first round of the 57-question suite 11 passed. One question asked for products with at least 100 rated orders and the answer included a product with 56. We found these by comparing every table with SQL over the raw CSVs. After the fixes 56 of 57 match.

**It wrote its own definitions, and it answered a causal question.** Writing SQL directly, the model got 41 of 50 benchmark questions right; most misses used its own meaning of "late" or "negative", and the SQL still ran. With the typed plan it once answered "What caused buyer anxiety in 2018?" with review counts. The benchmark flagged it and we added a check and a test.

The errors that running the code could not show were the hard ones: a demo that works without the part we cared about, SQL that runs with the wrong definition, and a statement about what a document says. We found the first by asking, the second with reference queries from the raw data, and the third by looking up the line.
