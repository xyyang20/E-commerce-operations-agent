# E-commerce Operations Agent

**DSC 200 · Data Science Programming · Fall 2026**
Commerce Lens is the local workbench for the *E-commerce Operations Agent*. Ask about Brazilian marketplace orders, run nine repeatable operations analyses, or inspect the data and SQL behind an answer.

**The default is offline demo mode.** With the course dataset imported, all nine analysis skills run on real Olist records with no API key. A configured compatible model plans both free-form questions and skills selected in the workbench. The workbench identifies whether a particular run used a local skill or a provider.

[Download the current complete project ZIP](https://github.com/Romanticjojo/ecommerce-operations-agent/releases/latest/download/commerce-lens.zip) · [Four-page course project update (PDF)](docs/course/project-update-spec.pdf) · [Original v1.0 walkthrough (MP4)](https://raw.githubusercontent.com/Romanticjojo/ecommerce-operations-agent/main/docs/media/K03-workbench.mp4)

![The English question workspace showing the skill directory and merchant scorecard scope](docs/images/analysis-skills.png)

## Course scope and team roles

Commerce Lens helps marketplace operations teams monitor sales across sellers and assess whether late deliveries are associated with low customer ratings. Operators submit questions in natural language or select a predefined analysis and receive tables, charts and traceable evidence from historical Olist data.

- **In scope** — Sales totals, trends and rankings, late-versus-on-time review comparisons, and an evidence trail for completed runs.
- **Out of scope** — Store actions, inventory management, traffic, refunds, costs, causal claims and multi-user hosting. Product sales outlook uses historical unit sales. The source data contains no inventory counts.

| Team member | Role in the November 23 project spec |
|---|---|
| Xiaoying Yang | Load, clean and preprocess the data and prepare datasets for the agent. |
| Kaiqiao Hu and Yue Gao | Build the agent, implement its tools and logic, and develop the user interface. |
| Yiru Chen | Test the agent, check result accuracy, work with the team on fixes, and prepare the final submission. |

## Windows setup

### Start the workbench

Open PowerShell in the project root, where `README.md` and `compose.yaml` are located. After completing the first-time setup, run:

```powershell
.\.venv\Scripts\python.exe -m uvicorn commerce.api:app --host 127.0.0.1 --port 8731
```

When Uvicorn reports that it is running, open the [workbench](http://127.0.0.1:8731). Leave the terminal open while using the app. Press `Ctrl+C` to stop it.

### First-time setup

Install Python 3.11 and Node.js 22. Check them with `py -3.11 --version` and `node --version`. Run these commands from the project root. Installing dependencies and downloading the course dataset require internet access.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r evaluation/kaggle_olist/requirements.txt
Push-Location frontend
npm.cmd ci --no-audit --no-fund
npm.cmd run build
Pop-Location
.\.venv\Scripts\python.exe -m commerce.cli olist
```

The frontend build goes to `frontend/dist` and the database to `runtime/commerce.duckdb`. Start the workbench and check that the overview identifies Olist v2 with 99,441 orders. The built-in analyses require no API key.

To import existing Olist v2 CSVs, run `.\.venv\Scripts\python.exe -m commerce.cli import "C:\path\to\olist-csvs"` with the path to the extracted files. To try the UI with a small synthetic dataset, run `.\.venv\Scripts\python.exe -m commerce.cli demo`.

### Troubleshooting

- **Port 8731 is in use.** Open the workbench URL to see if it is already running. If another app uses the port, start Uvicorn with `--port 8732` and open [the alternate workbench URL](http://127.0.0.1:8732).
- **Frontend changes are missing.** Run `npm.cmd run build` in `frontend`. If dependencies changed, run `npm.cmd ci --no-audit --no-fund` first. If Node.js is installed under `runtime/tools/node`, add the directory containing `node.exe` and `npm.cmd` to the current terminal's `PATH`.
- **The virtual environment or database is missing.** Repeat the relevant first-time setup steps. The `data_ready` field in the [health endpoint](http://127.0.0.1:8731/api/health) indicates whether the database file exists.

## Run the course dataset locally

Install Docker with Docker Compose. From the repository root, run:

```sh
docker compose build
docker compose run --rm workbench python -m commerce.cli olist
docker compose up -d --wait
```

Open [the workbench](http://127.0.0.1:8731). The import downloads **version 2** of `olistbr/brazilian-ecommerce` through KaggleHub, builds a local DuckDB database and installs it into the shared Compose volume. The first import requires internet access. Subsequent starts only need `docker compose up -d --wait`. The overview identifies the dataset currently loaded. Use `docker compose down` to stop.

For a native installation on macOS or Linux, use Python 3.11 and Node.js 22:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r evaluation/kaggle_olist/requirements.txt
.venv/bin/python -m commerce.cli olist
./scripts/start.sh
```

The native script builds the frontend and serves it on port 8731. Set `PORT` to choose another port and `LENS_HOME` to choose the local database directory (default `runtime/`). Native and container installations use separate storage. If you already have the official CSVs, use `.venv/bin/python -m commerce.cli import /path/to/unzipped-olist`. To try the UI without the Kaggle download, starting an empty installation without the import creates a small synthetic fixture. All course figures below use Olist v2.

## Data scope and worked examples

The **Brazilian E-Commerce Public Dataset by Olist** contains anonymized marketplace orders. Version 2 has **99,441 orders**, purchased from **September 4, 2016 through October 17, 2018**. These are partial calendar years. We retain orders, items, payments, customers, products, sellers and reviews as separate relations. The category translation CSV supplies English labels. The ninth CSV, geolocation, is audited for its row count and fingerprint. The analysis skills use order records, item lines and state codes. [Official dataset and data license](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [Data dictionary](docs/data-dictionary.md)

| Task | How to reproduce it in the English UI | Olist v2 result or interpretation |
|---|---|---|
| Reconcile sales | Ask **What is total item revenue?** Open the query evidence. | **BRL 13,221,498.11** across 96,478 delivered orders. The figure sums item prices and excludes freight. Item and payment totals are aggregated separately. |
| Compare products over time | Ask **Show the top 10 product categories by item revenue in 2018.** Switch from chart to table. | Ranks categories by delivered item revenue within the recorded portion of 2018. Date filters use purchase time, with an exclusive end date. |
| Investigate negative reviews | Open **Ask the agent → Delivery comparison** and run the timestamp comparison. Repeat with the calendar-day definition. | Among 95,824 eligible reviewed orders, 4,142 of 7,661 late orders and 8,130 of 88,163 on-time orders scored 1–2. The difference was **44.84 percentage points**. The comparison establishes an association. |

The primary review analysis selects one eligible review per delivered order and requires valid scores plus actual and estimated delivery times. Group denominators, the 95% confidence interval and exclusions are available in the investigation. The dataset does not establish why an individual customer gave a low score. Live storefront actions, causal estimates and automated interventions are outside this course project.

## Architecture

The browser workbench sends a question or selected skill and an optional purchase window to the FastAPI backend. In offline mode, the backend uses local analysis logic. With a provider configured, it sends planning inputs, validates the returned JSON plan and compiles it into SQL. A separate, bounded, read-only DuckDB worker queries a snapshot pinned to the run. Raw review comments and query results stay local. SQLite stores run history separately from the analytical snapshot. Run details and JSON exports preserve the available SQL, filters, snapshot, metric definitions, timing and outcome.

The Olist v2 snapshot keeps orders, items, payments, reviews, customers, products, sellers and category translations in separate relations. Items and payments each have their own sequence within an order. Reviews can have repeated IDs. The import manifest records source file hashes and row counts, including an audit of the geolocation CSV. Purchase windows include the start and exclude the end. Timestamps are treated as local, with an unspecified time zone.

The project spec includes three UML diagrams on page 3. The **component diagram** shows what crosses the provider boundary and where SQL is isolated. The **sequence diagram** shows planning, validation, execution and history writes in order, including how an exclusive end date reaches the query. The **state machine** shows the single repair path and the terminal outcomes, including insufficient data and clarification required. [Project spec and UML diagrams](docs/course/project-update.pdf)

## Run an analysis skill

Open **Ask the agent → Questions & skills**. Choose a procedure, read its scope, and select **Run skill**. Use **Purchase dates** to change the observation window. The result includes its SQL, assumptions and snapshot. Use **Export result** for the full data, or **Run history** to revisit the decision.

| Skill | Decision or output |
|---|---|
| Sales and growth | Compare revenue, buyers, purchase frequency, basket value and category contributions. |
| Customer retention and value | Compare 90-day repeat purchase and spend across first-purchase categories. |
| Products and categories | Identify unit gains and losses, then check how many sellers serve each category. |
| Price and volume | Compare realized price and unit changes for the same SKU across adjacent months. |
| Seller performance and growth | Find sellers with sustained revenue growth and inspect their market share. |
| Delivery performance | Identify state lanes and single-seller order groups with frequent late deliveries. |
| Reviews and aftercare | Find products with a high volume of low ratings, recurring feedback themes and Portuguese sentiment cues. |
| Merchant scorecard | Inspect and export every eligible seller's rank, adjusted score and underlying counts. |
| Product sales outlook | Compare SKU unit trajectories and select a next-month inventory or assortment check. |

The two former sidebar pages now live under **Ask the agent**. **Delivery comparison** retains both lateness definitions, confidence intervals and exclusions. **Data reference** covers tables, metric definitions and import quality. Overview links and existing bookmarks open these tools directly.

The full Olist v2 scorecard ranks **784 sellers**. The product review analysis covers **92,673** attributable rated orders. A historical SKU example sold **2 → 8 → 21 units** in May–July 2018, supporting a small August reorder test after a stock check. [Merchant scoring and Portuguese sentiment rules](docs/merchant-scoring.md) · [Sales and planning methods](docs/operations-methods.md) · [Results for all nine skills](evaluation/skill_checks/REPORT.md)

## Configure a language model

The agent accepts an OpenAI-compatible Chat Completions endpoint. In the **project root**, next to `compose.yaml`, copy `.env.example` to `.env` on first setup and edit the local file.

```dotenv
LLM_BASE_URL=https://api.example.com/v1
LLM_MODEL=your-provider-model-id
LLM_API_KEY=your-local-key
```

Use the provider's **base URL**, including any required version prefix. The adapter appends `/chat/completions`. Set the exact **model ID** supported by the provider. The **API key** can be empty for a local endpoint that accepts unauthenticated requests. When using Docker, the endpoint must be reachable from the container. Keep credentials out of Git.

Recreate the container with `docker compose up -d --force-recreate --wait`, or restart `./scripts/start.sh` for a native installation. Open the mode control in the upper right to check the configured model ID. Submit a sales question and inspect its evidence to verify a real call. For free-form questions the model receives the question, supported actions and purchase-date controls. When you click **Run skill**, the model receives that procedure's ID, scope and steps. It returns a JSON plan. The agent validates the plan and runs the read-only SQL on the local snapshot. Raw comments and result tables stay local. A selected skill cannot be substituted or narrowed to invented dates. A provider error is shown in the workbench.

To test your configured model against Olist, run the following with the workbench running. The suite submits test questions and saves their results in workbench history. Use a separate test workspace if you want to keep them apart from your own questions.

```sh
.venv/bin/python -m evaluation.skill_checks.model_routing --app-url http://127.0.0.1:8731 --out runtime/my-model-results.json
```

[Live model test cases and findings](evaluation/skill_checks/MODEL-REPORT.md)

## Reproduce the checks

From the project root with the native environment installed:

```sh
.venv/bin/python -m pytest -q tests
.venv/bin/python -m pytest -q evaluation/kaggle_olist/cases.py --olist-version 2
.venv/bin/python -m commerce.cli evaluate --mode reference
.venv/bin/python -m commerce.cli evaluate --mode demo --output runtime/demo-report
```

The application suite checks imports, statistics, query restrictions, model-adapter contracts and HTTP behavior. The 15 Kaggle acceptance cases run a real local API against a fresh snapshot and compare it to calculations from the original CSVs. The separate 55-question real-model benchmark compares direct SQL with structured plans. Run `python -m commerce.cli evaluate --mode model` with a configured provider. The benchmark and its human review are pending. [Acceptance report](evaluation/kaggle_olist/verified/REPORT.md) · [Runnable test package](evaluation/kaggle_olist/olist-kaggle-acceptance.zip) · [Recorded K03 test (MP4)](https://raw.githubusercontent.com/Romanticjojo/ecommerce-operations-agent/main/evaluation/kaggle_olist/media/K03-revenue.mp4)

## Code check-in

### Progress against the spec

The implementation status below reflects the project materials. The six selected tests have written expectations in the spec. Their pass/fail outcomes were unavailable for this check-in. The separate Kaggle acceptance cases and worked examples have their own reports and do not establish the outcome of a selected spec test.

| Requirement | Check-in status | Verification in the spec |
|---|---|---|
| FR-01 · Filtered sales and matching grouped charts | **Reported implemented.** Sales answers include tables and grouped charts using defined metrics and purchase filters. | UT-01, FT-01 · pass/fail unverified |
| FR-02 · Delivery comparison | **Reported implemented.** The investigation exposes both lateness definitions, group counts and rates, inference and exclusions. | UT-03, FT-02 · pass/fail unverified |
| FR-03 · Run retrieval and outcomes | **Reported implemented.** Run history preserves available evidence by run ID. The spec defines separate outcomes for empty results and failures. | FT-01 through FT-03 · pass/fail unverified |
| NFR-01 · Read-only query boundary | **Controls reported implemented.** The spec requires a bounded, read-only worker and zero accepted prohibited cases in the supplied suite. | UT-02, FT-03 · pass/fail unverified |
| NFR-02 · Snapshot reproducibility and model accuracy | **In progress.** Snapshot IDs are designed to match across identical imports. The real-model targets are at least 90% result accuracy on answerable questions and 95% SQL success. | UT-01 · pass/fail unverified. The 55-question model benchmark and human review are pending. |
| NFR-03 · SQL performance and bounds | **In progress.** The spec sets a 15-second SQL deadline, a 1,000-row return cap, one DuckDB query thread and a 128 MB worker memory setting. Local SQL p95 must be below 2 seconds on the fixed Olist v2 suite, with hardware recorded and model latency measured separately. | FT-03 and timed reference suite · outcomes unverified. |

The selected test expectations and their full fixtures, steps and postconditions are in the [project spec](docs/course/project-update.pdf).

| Selected test | Expected behavior | Pass/fail |
|---|---|---|
| UT-01 · Join grain | The fixture produces one order and BRL 30 each in item revenue, payments and average order value. Reimporting produces the same snapshot ID. | Unverified |
| UT-02 · Query boundary | All prohibited cases are rejected. The allowed aggregate returns BRL 30, with the snapshot hash and external marker intact. | Unverified |
| UT-03 · Inference | The populated fixture yields negative-review rates of 50% and 10%, a difference of 40 percentage points and a 95% interval of about [0.116, 0.613]. An empty group yields a null p-value. | Unverified |
| FT-01 · Sales and history | The 2018 top-ten category ranking matches the reference, the chart matches the table and retrieval returns the original evidence. | Unverified |
| FT-02 · Delivery sensitivity | A same-day late delivery becomes on time under calendar-day comparison. The eligible count stays fixed and both runs show uncertainty and exclusions. | Unverified |
| FT-03 · Bounds and recovery | Empty, rejected and timed-out requests have distinct outcomes. Large results are capped at 1,000 rows with truncation reported. A later valid request succeeds and the previous run remains retrievable. | Unverified |

**Spec changes suggested by implementation.** The spec records a January planning bug caused by using January 31 as the exclusive end date. Make the rule concrete with a January example that uses February 1 as the exclusive end and checks that January 31 purchases are included. Before fixing the remaining regression expectations, settle Q15's delivery cutoff, Q12/Q30's ranking size, Q27's seller attribution and benchmark population, and Q38's duration grain and percentile method. Record the test machine and the benchmark provider and model with the results.

### Code reflection — student-authored only

> **Student-authored placeholder.** Replace this block and the prompts below with a reflection of one to two paragraphs written by the students without AI-generated prose.

- What part of the code did you work on, and what did you learn while developing it?
- What challenge surprised you, or what turned out easier or harder than you expected?
- What concrete decision, debugging experience or trade-off would you approach differently next time?

## Course and engineering materials

| Material | Location |
|---|---|
| Project update, requirements selected for grading, three UML diagrams and six selected tests | [PDF](docs/course/project-update.pdf) · [Editable source](docs/course/project-update.md) |
| Requirements, architecture and acceptance criteria | [PRD](docs/PRD.md) · [Architecture](docs/architecture.md) · [Acceptance plan](docs/acceptance.md) |
| Data model, metric definitions and local operation | [Data dictionary](docs/data-dictionary.md) · [Operator guide](docs/operator-guide.md) |
| Check-in status, limitations and design decisions | [Verification](docs/verification.md) · [Project status](docs/project-status.md) · [Design](DESIGN.md) · [Source review](docs/source-review.md) |

The code is distributed under the [MIT license](LICENSE). Olist publishes its dataset under CC BY-NC-SA 4.0. The repository distributes code, download instructions and aggregate results. Design references include [DB-GPT](https://github.com/eosphoros-ai/DB-GPT) and [DesignMD Apple](https://designmd.me/discover/apple).
