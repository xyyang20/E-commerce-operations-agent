# Agent-use log

DSC 200 · Milestone 3 · E-commerce Operations Agent

We used three AI tools during development:

- **ChatGPT** for a first draft of the project plan before M2, and to review drafts of our documents.
- **Codex** to build the first version in November: the import, the agent, the web interface and the first tests.
- **Claude Code** for the M3 work: the real-model benchmark, the scaling measurement, fixes and documents.

The product also has a language model inside it that plans each question. We ran it with `deepseek-flash` for the benchmark and with a small local model, Qwen2.5-1.5B-Instruct, for the skill test.

## What we used it for

| Area | Our part | The agent's part |
|---|---|---|
| Data | Chose the Olist dataset and settled the metric definitions (revenue is item price without freight, dates filter on purchase time) | Wrote the import, the reporting views and the import checks |
| Agent | Selected React, FastAPI and DuckDB from the three options the agent compared. Required that skills run through the model. Decided how causal and unanswerable questions are handled | Wrote the plan schema, SQL compiler, read-only worker and skills |
| Interface | Asked for a web workbench, then a redesign, and named the skills for marketplace operators | Implemented the React pages |
| Testing | Asked for test cases on the real dataset and 57 business questions with a live model. Decided what to measure for M3 | Wrote test code, reference queries and the scaling script; ran the benchmarks |
| Documents | Wrote the Reflection section and the peer evaluations without AI | Drafted the other documents |

Results are checked against values that do not come from the application: hand-counted fixtures, SQL over the raw CSVs, and reference queries for the benchmark.

## When the AI was wrong

**"Run skill" bypassed the model.** We asked for the skills to be tested with a real model. That showed the button ran the local analysis directly, even with a model configured. Both paths now go through the model, and each run records the model call.

**It said a document contained something it did not.** The agent said the Newcombe–Wilson interval and Fisher's exact test were in the current brief. A search of the file showed they were only in the M2 PDF.

**The scaling script assumed every query would succeed.** It crashed at 10× the data. The query had run out of memory at the worker's 128 MB limit. The script now records the failure, and our report says the memory budget is not met at 7× and 10×.

**The model inside the product answered simpler questions than the ones asked.** In the first round of our 57 questions only 11 answers matched SQL over the raw CSVs. The plan could hold only one metric and one grouping, and some skills ignored a condition in the question. After the plan was extended and the skills check those conditions, 56 of 57 match.
