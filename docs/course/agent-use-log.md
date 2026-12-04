# Agent-use Log: Commerce Lens

DSC 200 · Milestone 3 · E-commerce Operations Agent

## AI Tools and Usage

- **ChatGPT:** Drafted the initial project plan before M2 and reviewed document drafts.
- **Codex:** Built the first version in November, including data import, the agent, the web interface and initial tests.
- **Claude Code:** Supported M3 benchmarking with a real model, scaling measurements, fixes and documentation.

The product also uses a language model to plan each question. We used deepseek-flash for the benchmark and Qwen2.5-1.5B-Instruct, a small local model, for the skill test.

## Human and Agent Contributions

| Area | Human contributions | Agent contributions |
|---|---|---|
| Data | Selected Olist and defined revenue as item price excluding freight, with filters based on purchase time. | Wrote the import, reporting views and import checks. |
| Agent | Selected React, FastAPI and DuckDB from three options; required model-based skills and decided how to handle causal and unanswerable questions. | Wrote the plan schema, SQL compiler, read-only worker and skills. |
| Interface | Requested a web workbench and redesign; named skills for marketplace operators. | Implemented the React pages. |
| Testing | Requested real-data tests and 57 business questions with a live model; selected M3 measurements. | Wrote tests, reference queries and scaling script; ran benchmarks. |
| Documents | Wrote the Reflection section and peer evaluations without AI. | Drafted the other documents. |

We checked results against independent evidence: hand-counted fixtures, SQL over the raw CSVs and benchmark reference queries.

## Agent Errors and Verification

- **Skill execution bypassed the model.** Real-model skill testing showed that the Run skill button executed local analysis directly even with a model configured. Both execution paths now go through the model, and each run records the model call.
- **Incorrect document reference.** The agent claimed the current brief contained the Newcombe–Wilson interval and Fisher’s exact test. Searching the file showed that these were only in the M2 PDF.
- **Scaling script assumed success.** The script crashed at 10× data because a query exceeded the 128 MB worker limit. It now records failures, and the report identifies the memory-budget failures at 7× and 10×.
- **Incomplete answers from the product model.** In the first browser round only 11 of 57 questions met the full acceptance criteria. The plan supported only one metric and grouping, and some skills ignored conditions. After extending the plan and adding condition checks, 56 of 57 results matched SQL over the raw CSVs in the API regression.
