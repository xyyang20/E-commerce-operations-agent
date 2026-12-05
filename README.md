# E-commerce Operations Agent

**DSC 200 · Data Science Programming · Fall 2026** · Xiaoying Yang, Kaiqiao Hu, Yue Gao, Yiru Chen

Commerce Lens is a local workbench for marketplace operations teams. Ask a sales or delivery question about the Olist marketplace in English or Chinese, or run a fixed analysis, and get a table, a chart and the SQL behind the answer.

A language model turns the question into a typed plan. Our code compiles the plan into SQL and runs it in a read-only worker on the local database. The model is sent the question and the schema, not the data.

![The question workspace with the skill directory](docs/images/analysis-skills.png)

**Milestone 3:** [Final report](docs/course/final-report.pdf) · [Final spec](docs/course/final-spec.pdf) · [Agent-use log](https://github.com/xyyang20/E-commerce-operations-agent/blob/main/docs/course/agent-use-log.md) · [All course materials](#course-materials)

## Contents

1. [Scope](#scope)
2. [Install and run](#install-and-run)
3. [Use the workbench](#use-the-workbench)
4. [Connect a language model](#connect-a-language-model-optional)
5. [Tests and checks](#tests-and-checks)
6. [Results](#results)
7. [Repository layout](#repository-layout)
8. [Team and reflection](#team-and-reflection)
9. [Course materials](#course-materials)

## Scope

- **In scope.** Sales totals, trends and rankings; the comparison of negative reviews between late and on-time orders; a saved record of the query behind every answer.
- **Out of scope.** Store actions, inventory management, traffic, refunds, costs, causal claims and multi-user hosting. The source data has no inventory counts, so the **Restock watchlist** skill works from historical unit sales.

**Data.** The [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), version 2: 99,441 orders from 3,095 sellers, purchased from September 4, 2016 through October 17, 2018 (both end years are partial). Orders, items, payments, customers, products, sellers and reviews are kept as separate tables. The category translation file supplies English labels. The geolocation file is only audited for row count and fingerprint. [Data dictionary](docs/data-dictionary.md)

## Install and run

The workbench runs without an API key. Fixed analyses and the example questions work offline; a configured model is needed only for free-form questions.

### Docker

```sh
docker compose build
docker compose run --rm workbench python -m commerce.cli olist
docker compose up -d --wait
```

Open http://127.0.0.1:8731. Stop with `docker compose down`.

### Native (macOS or Linux, Python 3.11 and Node.js 22)

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r evaluation/kaggle_olist/requirements.txt
.venv/bin/python -m commerce.cli olist
./scripts/start.sh
```

The script builds the frontend and serves the workbench on port 8731.

### Notes

- `commerce.cli olist` downloads Olist v2 through KaggleHub and builds a local DuckDB database. Only the first import needs internet access.
- If you already have the CSVs: `.venv/bin/python -m commerce.cli import /path/to/unzipped-olist`.
- Without any import, the workbench starts on a small synthetic dataset so the UI can be tried. All figures in this README use Olist v2.
- `PORT` changes the port. `LENS_HOME` changes the database directory (default `runtime/`). Docker and native installations keep separate storage.
- Dependencies are pinned in `requirements.lock` and `frontend/package-lock.json`.

## Use the workbench

### Ask a question

| Task | What to do | Result on Olist v2 |
|---|---|---|
| Reconcile sales | Ask **What is total item revenue?** and open the query evidence. | **BRL 13,221,498.11** across 96,478 delivered orders. Item prices only, freight excluded. |
| Compare categories | Ask **Show the top 10 product categories by item revenue in 2018.** Switch between chart and table. | Categories ranked by delivered item revenue. Dates filter on purchase time and the end date is exclusive. |
| Compare late and on-time orders | Open **Ask the agent → Delivery comparison** and run it with the timestamp definition, then the calendar-day definition. | 4,142 of 7,661 late orders and 8,130 of 88,163 on-time orders scored 1–2 stars, a difference of **44.84 percentage points**. This is an association, not a cause. |

When a question leaves a choice open or the data cannot answer it, the agent asks for clarification. When a valid question matches no rows it reports insufficient data, not zero. Requests that would change data are rejected.

### Run an analysis skill

Open **Ask the agent → Questions & skills**, choose a skill, read its scope and select **Run skill**. **Purchase dates** changes the window. Each result shows its SQL, assumptions and snapshot, and can be exported or reopened from **Run history**.

| Skill | What it answers |
|---|---|
| Sales growth drivers | How revenue, buyers, purchase frequency, basket value and categories contributed to a change. |
| 90-day buyer repurchase | Repeat purchase and spend within 90 days, by first-purchase category. |
| Category sales movers | Which categories gained or lost units, and how many sellers serve each. |
| Price vs. sales volume | How price and units changed for the same SKU across adjacent months. |
| High-growth sellers | Sellers with sustained revenue growth and their market share. |
| Late delivery hotspots | State lanes and single-seller order groups with frequent late deliveries. |
| Negative review diagnosis | Products with many low ratings, recurring themes and Portuguese sentiment cues. |
| Seller service scorecard | Every eligible seller's rank, adjusted score and underlying counts. |
| Restock watchlist | SKU unit trajectories to check before next month. |
| Late delivery & bad reviews | The delivery comparison above, with both lateness definitions, intervals and exclusions. |

Methods: [Seller scoring and sentiment rules](docs/merchant-scoring.md) · [Sales and planning methods](docs/operations-methods.md) · [Results for the nine backend skills](evaluation/skill_checks/REPORT.md) · [Operator guide](docs/operator-guide.md)

## Connect a language model (optional)

The agent accepts any OpenAI-compatible Chat Completions endpoint. Copy `.env.example` to `.env` in the project root and fill in:

```dotenv
LLM_BASE_URL=https://api.example.com/v1
LLM_MODEL=your-provider-model-id
LLM_API_KEY=your-local-key
```

- `LLM_BASE_URL` is the provider's base URL including any version prefix. The adapter appends `/chat/completions`.
- `LLM_API_KEY` may be empty for a local endpoint. With Docker, the endpoint must be reachable from the container.
- `.env` is ignored by Git. Keep credentials out of the repository.

Restart with `docker compose up -d --force-recreate --wait` or `./scripts/start.sh`. The mode control in the upper right shows the configured model. The evidence panel of each answer shows whether a model call was made.

What the model receives: for a free-form question, the question, the supported actions and the date controls; for **Run skill**, that skill's ID, scope and steps. It returns a JSON plan, which the agent validates before running anything. Review comments and result tables stay on the local machine.

## Tests and checks

Run from the project root with the native environment installed.

| Command | What it checks | Runs in CI |
|---|---|---|
| `.venv/bin/python -m pytest -q tests` | 85 tests: import and data checks, metric totals, statistics, query restrictions, model adapter, HTTP API | Yes |
| `cd frontend && npm ci && npm run build && npm test` | Frontend build and 11 tests | Yes |
| `.venv/bin/python -m commerce.cli evaluate --mode reference` | The 50 reference queries of the benchmark execute | Yes |
| `.venv/bin/python -m pytest -q evaluation/kaggle_olist/cases.py --olist-version 2` | 15 cases recomputed from the raw Olist CSVs against the running API | No, needs the dataset |
| `.venv/bin/python -m commerce.cli evaluate --mode model` | 55-question benchmark, direct SQL against typed plan | No, needs a model |
| `.venv/bin/python scripts/scaling_benchmark.py <olist-csv-dir>` | Import and query times at 1× to 10× the orders | No, needs the dataset |
| `.venv/bin/python -m evaluation.skill_checks.model_routing --app-url http://127.0.0.1:8731 --out runtime/my-model-results.json` | Skill routing with your configured model, against a running workbench | No, needs a model |

CI ([workflow](.github/workflows/ci.yml)) also builds the container and queries it. The import checks the input data before it replaces the current snapshot: column types, missing and duplicate keys, review scores outside 1–5 and orphan foreign keys.

## Results

| Requirement | Status and evidence |
|---|---|
| FR-01 to FR-03 | Met. Sales questions, both delivery definitions and run retrieval match the reference in the 57-question regression (56 of 57) and pass the 15 acceptance cases. |
| FR-09a to FR-09c | Met. With a real model all 5 unanswerable benchmark questions end in a clarification and none returns a number; FT-03 passes for the empty period and the rejected request. |
| NFR-01 | Met. The safety suite rejected every prohibited case and the database hash stayed unchanged. |
| NFR-02 | Met. Repeat import passes. On the 55-question benchmark with a real model (deepseek-flash) the full plan answered 50 of 50 answerable questions with 100% SQL success; direct SQL reached 41 of 50. |
| NFR-03 | Met at Olist size and up to 5× the orders: SQL p95 was 16.68 ms over 50 reference queries and every measured step stays under 2 s. Not met at 7× and 10×, where the sales ranking exceeds the 128 MB worker limit. Timeout recovery and the 1,000-row cap pass. |

- **Selected tests.** UT-01 to UT-03 and FT-01 to FT-03 from the spec pass.
- **Ground truth.** 96,478 of 99,441 orders were delivered, with BRL 13,221,498.11 in item revenue, matching an independent pass over the CSVs. Among 95,824 eligible reviewed orders, 54.07% of late and 9.22% of on-time orders scored 1–2 stars by timestamp (62.42% and 9.27% by calendar date). The risk difference is 44.84 points, 95% interval 43.71 to 45.97.
- **57-question suite.** 57 Chinese business questions were asked with a live model and every table was checked against our own SQL over the raw CSVs. The first browser round passed 11 of 57. After fixes, 56 of 57 match in the API regression; the remaining case returned 15 of 16 sellers in that run and matched in two others. [Per-case results](evaluation/reports/remediation-regression-results.md)
- **Real-model benchmark and scaling.** [Verification record](docs/verification.md) · [Benchmark report](evaluation/reports/model-benchmark/report.json) · [Scaling results](evaluation/reports/scaling/results.json) · [Live model skill tests](evaluation/skill_checks/MODEL-REPORT.md) · [Acceptance report](evaluation/kaggle_olist/verified/REPORT.md)

## Repository layout

| Path | Contents |
|---|---|
| `commerce/` | Backend: import and data checks (`data.py`), plan schema (`plans.py`), agent (`agent.py`), SQL guard and worker (`query_guard.py`, `query_worker.py`), statistics (`stats.py`), skills, API (`api.py`), CLI (`cli.py`) |
| `frontend/` | React workbench |
| `tests/` | Backend tests |
| `evaluation/` | Benchmark questions, Olist acceptance cases, skill checks and saved reports |
| `scripts/` | Launcher, browser smoke test, scaling benchmark |
| `docs/` | Spec, PRD, architecture, verification record and course documents |

## Team and reflection

| Team member | Contributions |
|---|---|
| Xiaoying Yang | Data loading, cleaning, preprocessing, database preparation, scalability evaluation, project documentation, and repository integration. |
| Yue Gao | System architecture, agent development, LLM integration, tools and skills, and business logic, with a focus on frontend development, user interaction, data visualization, and model benchmarking. |
| Kaiqiao Hu | System architecture, agent development, LLM integration, tools and skills, and business logic, with a focus on backend development, API implementation, SQL compilation and execution, and database integration. |
| Yiru Chen | Test strategy design, test case development, business accuracy validation, end-to-end testing, collaborative debugging, CI validation, and final submission preparation. |

At the beginning of the project, we were not fully clear about the system architecture and how many functional modules we wanted to include. For example, the data dashboard and the agent required different technical frameworks, which made the initial development more complicated than we expected. Another challenge was that SQL could execute successfully without returning the correct business results. For the question "What was the total sales revenue in 2018?", we initially included freight costs in the revenue calculation. We were also unsure whether to filter orders by purchase date or delivery date. These unclear business definitions led to repeated changes in our code.

In our first round of testing, only 11 out of 57 questions passed. As we tested and fixed the system, we found several cases that we had overlooked during development, such as missing January 31 in a monthly query, not explaining why no data was available for a period outside the dataset, failing to handle Chinese questions, and inconsistent definitions for month-end order statistics. After debugging and refining the query logic, 56 out of 57 questions matched the reference results. If we were to start again, we would spend more time defining the system architecture, functional boundaries, and business logic before writing the code. We would also identify test cases and edge cases earlier and test each module during development rather than waiting until most of the features were completed.

## Course materials

### Milestone 3

| Topic | Where to look |
|---|---|
| Specification | [Final spec](docs/course/final-spec.pdf): nine ranked requirements, each with its input and expected result (page 2), and progress against them (page 5) |
| Tests and data checks | [Tests and checks](#tests-and-checks): what runs in CI and what runs by hand · [CI workflow](.github/workflows/ci.yml) · [Verification record](docs/verification.md): which test covers UT-01 to FT-03, edge cases, import checks |
| Scaling | [Results](#results) · [Scaling section of the verification record](docs/verification.md#scaling--december-3-2026) · [Script](scripts/scaling_benchmark.py) · [Raw results](evaluation/reports/scaling/results.json) |
| Setup and code structure | [Install and run](#install-and-run) · [Repository layout](#repository-layout) · [requirements.lock](requirements.lock), [package-lock.json](frontend/package-lock.json), [Dockerfile](Dockerfile) |
| Final report | [final-report.pdf](docs/course/final-report.pdf) |
| Agent-use log | [agent-use-log.md](https://github.com/xyyang20/E-commerce-operations-agent/blob/main/docs/course/agent-use-log.md) |

### Spec versions

| Version | Document | What it is |
|---|---|---|
| Milestone 2 · November 23 | [project-update-spec.pdf](docs/course/project-update-spec.pdf) | The spec as submitted. Kept unchanged as the baseline. |
| Milestone 3 · December 4 | [final-spec.pdf](docs/course/final-spec.pdf) · [source](docs/course/final-spec.md) | The final spec. Requirements are rewritten as nine ranked items with acceptance checks. |

### Engineering references

| Topic | Document |
|---|---|
| Detailed requirements | [PRD](docs/PRD.md) |
| Design | [Architecture](docs/architecture.md) · [Design decisions](DESIGN.md) · [Data dictionary](docs/data-dictionary.md) |
| Testing | [Acceptance plan](docs/acceptance.md) · [Verification record](docs/verification.md) · [57-question results](evaluation/reports/remediation-regression-results.md) · [Benchmark report](evaluation/reports/model-benchmark/report.json) |
| Methods | [Seller scoring](docs/merchant-scoring.md) · [Operations methods](docs/operations-methods.md) |

The code is distributed under the [MIT license](LICENSE). Olist publishes its dataset under CC BY-NC-SA 4.0; this repository distributes code, download instructions and aggregate results only. Design references include [DB-GPT](https://github.com/eosphoros-ai/DB-GPT) and [DesignMD Apple](https://designmd.me/discover/apple).
