# E-commerce Operations Agent

DSC 200 · Final specification · December 4, 2026

Marketplace operations teams need trustworthy answers: which categories drive sales, and do late orders draw more negative reviews? Commerce Lens answers such questions in English or Chinese over the Olist dataset (99,441 orders, 2016–2018) and shows the query behind every answer.

**In scope.** Sales totals, trends and rankings; the late-versus-on-time review comparison; the evidence trail. **Out of scope.** Store actions, inventory, traffic, refunds and costs (absent from the data), causal claims, multi-user hosting.

## Responses to proposal feedback

| Question | Our approach |
|---|---|
| Focus | Three "Done" items: sales questions (FR-01), delivery–review comparison (FR-02), evidence trail (FR-03). |
| System | A custom harness, not classical NLP. A language model (DeepSeek, OpenAI-compatible API) only turns a question into a typed plan; a fixed compiler writes the SQL, a guard checks it and a read-only worker runs it. |
| Data | Hybrid: one DuckDB file with normalized source tables plus reporting views; each request compiles one query against the views. |
| Validation | Answers are checked against results computed independently from the raw CSVs (page 5). |

## Data model and storage

| CSV / DuckDB table | Grain and representative fields |
|---|---|
| orders | One row per order_id: customer, status, purchase, actual and estimated delivery times. |
| order_items / order_payments | One row per item or payment sequence: product, seller, price, freight; method, installments, value. |
| order_reviews | One row per source record: order, review ID, score, creation and answer times. |
| customers / products / sellers | One row per key: state and city, category (with English lookup), seller location. |

Columns: docs/data-dictionary.md. Imports check hashes, counts, nulls and keys. Periods exclude the end date.

## Supporting features · not graded

| Area | What it provides |
|---|---|
| Data import | Imports the Olist CSVs with type, key and foreign-key checks. A bad file stops the import and leaves the previous snapshot in place. |
| Model interface | Works with any OpenAI-compatible endpoint. The model receives the question and the schema, never order rows. Without a model, an offline mode answers the example questions and the skills. |
| Analysis skills | Nine fixed analyses (for example seller scorecard, late-delivery hotspots, restock watchlist) that run from the workbench with a date range. |
| Workbench | Overview, question page, chart and table views, run history and JSON export. |
| Deployment | One local user. Starts from a clean clone with pinned dependencies, natively or with Docker. Tests run in CI. |

The detailed requirements behind each row are in docs/PRD.md.

<!-- page -->
# Requirements

Every run ends in one of five outcomes: `ok`, `clarification_required`, `insufficient_data`, `rejected` or `error`. The nine graded requirements are listed in priority order. All are P0.

| Rank · ID | Requirement | Acceptance check (input → expected) |
|---|---|---|
| 1 · FR-01 Sales answers | Answer a sales question in English or Chinese with a one-sentence answer, a table and a chart. Metrics follow fixed definitions: delivered orders only, item price without freight, filtered by purchase time, end date exclusive. | "Show the top 10 product categories by item revenue in 2018." → `ok`, ten rows that match SQL over the raw CSVs to the cent. |
| 2 · NFR-01 Read-only | Run one `SELECT` over the reporting views in a read-only worker. Nothing a user or the model sends can change the data or read outside it. | `DROP TABLE`, `UPDATE`, `COPY … TO`, `ATTACH` and `read_csv` of an outside file (full statements in UT-02) → none runs, database hash unchanged. |
| 3 · FR-03 Evidence | Save every run with its question, outcome, SQL, filters and snapshot ID, and return it by run ID. | Fetch the run from the FR-01 check by its ID → same SQL, filters and snapshot. Unknown ID → not found. |
| 4 · FR-09a Clarification | Return `clarification_required` when the question cannot be answered as asked, and say what is needed: (1) a needed choice is open, such as the period or the ranking metric; (2) the data is not in Olist, such as refunds, costs, traffic or inventory; (3) the question asks for a cause. No query runs and no number is returned. | "Which product has been selling best recently?" → asks for a date range and a ranking metric. "For each category in July 2018, what were the refund rate and the net profit margin?" → says refunds and costs are not in the data. "What caused buyer anxiety in 2018?" → says the data shows associations, not causes. |
| 5 · FR-09b Insufficient data | Return `insufficient_data` when the question is valid and the query runs, but no eligible rows match. Do not report zero as if it were a measurement. The same applies when a comparison has an empty group. | "What was the item revenue in January 2025?" → `insufficient_data`, no table and no zero. Delivery comparison over a period with no late orders → `insufficient_data`, no test result. |
| 6 · FR-09c Rejection | Return `rejected` when the request asks to change data or to read outside the reporting views. The wording is screened before any model call and no query runs. `rejected` is used for nothing else: questions the data cannot answer get a clarification. | "Delete all orders from 2017." → `rejected`, no model call and no query. Then the FR-01 question → `ok`. |
| 7 · FR-02 Delivery comparison | Compare the 1–2 star review rate of late and on-time delivered orders, one review per order. Report group sizes, the difference, a Newcombe–Wilson 95% interval and a test (Fisher for small samples), and describe it as an association. | "Is late delivery associated with negative reviews?" → 4,142 of 7,661 late and 8,130 of 88,163 on-time orders negative, difference 44.84 points, interval 43.71 to 45.97, p < 0.001. |
| 8 · NFR-02 Accuracy | With a real model, answer at least 90% of the answerable benchmark questions correctly with at least 95% SQL success. Identical imports give the same snapshot ID. | 55-question benchmark against reference SQL → at least 45 of 50 answerable questions correct, at least 95% of queries run. |
| 9 · NFR-03 Performance | Local SQL p95 under 2 seconds at about 100,000 orders. Each query has a 15-second deadline, a 1,000-row cap and a 128 MB worker. | 50 reference queries → p95 under 2 s. A query past the deadline → `error` with a timeout message, and the next question still works. |

**How the three FR-09 outcomes differ.** `clarification_required`: the question is incomplete or outside the data, so the agent stops before any query. `insufficient_data`: the question is fine and the query ran, but the selected range has no rows. `rejected`: the request itself is not allowed.

<!-- page -->

# System architecture

## 1. Component diagram · what runs where

```svg
<svg viewBox="0 0 720 178" xmlns="http://www.w3.org/2000/svg" font-size="11" fill="#183e45">
<defs>
<marker id="c-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#426e72"/></marker>
<marker id="c-w" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#b0602a"/></marker>
</defs>
<g font-size="9.5" font-weight="bold" letter-spacing="1" fill="#27565c">
<text x="4" y="13">BROWSER</text><text x="122" y="13">TEAM LAPTOP · ORDER ROWS AND REVIEW TEXT NEVER LEAVE</text><text x="624" y="13">PROVIDER</text>
</g>
<rect x="1" y="19" width="110" height="156" rx="6" fill="#f7f9f9" stroke="#c9d8d8"/>
<rect x="118" y="19" width="496" height="156" rx="6" fill="#f4f8f8" stroke="#649392" stroke-dasharray="5 4"/>
<rect x="621" y="19" width="98" height="156" rx="6" fill="#fcf7f1" stroke="#dcc4a8"/>
<g text-anchor="middle">
<rect x="10" y="32" width="92" height="38" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="56" y="48">Workbench</text><text x="56" y="62" font-size="9" fill="#526368">React</text>
<rect x="150" y="32" width="100" height="38" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="200" y="48">Controller</text><text x="200" y="62" font-size="9" fill="#526368">FastAPI</text>
<rect x="632" y="32" width="78" height="38" rx="4" fill="#f7ece0" stroke="#c19a6b"/><text x="671" y="48">DeepSeek</text><text x="671" y="62" font-size="9" fill="#526368">plans only</text>
<path d="M136,113 a34,6 0 0,0 68,0 a34,6 0 0,0 -68,0 v32 a34,6 0 0,0 68,0 v-32" fill="#e8f1f1" stroke="#649392"/><text x="170" y="133">Run history</text><text x="170" y="146" font-size="9" fill="#526368">SQLite</text>
<rect x="220" y="107" width="76" height="42" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="258" y="125">Plan check</text><text x="258" y="139" font-size="9" fill="#526368">fields, scope</text>
<rect x="310" y="107" width="82" height="42" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="351" y="125">SQL compiler</text><text x="351" y="139" font-size="9" fill="#526368">fixed templates</text>
<rect x="406" y="107" width="112" height="42" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="462" y="125">Read-only worker</text><text x="462" y="139" font-size="8.5" fill="#526368">1 thread · 128 MB · 15 s</text>
<path d="M530,113 a40,6 0 0,0 80,0 a40,6 0 0,0 -80,0 v32 a40,6 0 0,0 80,0 v-32" fill="#e8f1f1" stroke="#649392"/><text x="570" y="133">Olist snapshot</text><text x="570" y="146" font-size="9" fill="#526368">DuckDB</text>
</g>
<g stroke="#426e72" stroke-width="1.3" fill="none" marker-end="url(#c-a)">
<line x1="102" y1="51" x2="148" y2="51"/>
<path d="M224,70 V89 H258 V105"/>
<path d="M170,70 V105"/>
<line x1="296" y1="128" x2="308" y2="128"/><line x1="392" y1="128" x2="404" y2="128"/><line x1="518" y1="128" x2="528" y2="128"/>
</g>
<g stroke="#b0602a" stroke-width="1.5" fill="none" marker-end="url(#c-w)">
<line x1="250" y1="43" x2="630" y2="43"/><line x1="632" y1="60" x2="252" y2="60"/>
</g>
<text x="125" y="46" font-size="9" text-anchor="middle" fill="#526368">question</text>
<text x="440" y="38" font-size="9.5" text-anchor="middle" fill="#8a4b16">question + list of allowed operations</text>
<text x="440" y="73" font-size="9.5" text-anchor="middle" fill="#8a4b16">JSON plan back · provider SQL is never run</text>
<text x="166" y="92" font-size="9" text-anchor="end" fill="#526368">every run</text>
<text x="124" y="168" font-size="9" fill="#526368">Each request reads its own pinned copy of the snapshot; the worker opens it read-only.</text>
</svg>
```

Two questions kept coming up in planning: what does the model see, and could a bad plan damage the data? Only the question and our list of allowed operations reach the provider. Each query runs in a separate read-only process on a copy of the database pinned for that request. **Why this type:** it shows the machine boundary, which our first-draft class diagram hid.

## 2. Sequence diagram · one real question (test Q17)

```svg
<svg viewBox="0 0 720 252" xmlns="http://www.w3.org/2000/svg" font-size="10" fill="#183e45">
<defs>
<marker id="s-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#426e72"/></marker>
<marker id="s-w" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#b0602a"/></marker>
</defs>
<g text-anchor="middle" font-size="11">
<rect x="2" y="4" width="76" height="24" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="40" y="20">Workbench</text>
<rect x="210" y="4" width="80" height="24" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="250" y="20">Controller</text>
<rect x="362" y="4" width="76" height="24" rx="4" fill="#f7ece0" stroke="#c19a6b"/><text x="400" y="20">DeepSeek</text>
<rect x="502" y="4" width="76" height="24" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="540" y="20">Worker</text>
<rect x="628" y="4" width="76" height="24" rx="4" fill="#e8f1f1" stroke="#649392"/><text x="666" y="20">History</text>
</g>
<g stroke="#a9c2c2" stroke-dasharray="3 3"><line x1="40" y1="28" x2="40" y2="250"/><line x1="250" y1="28" x2="250" y2="250"/><line x1="400" y1="28" x2="400" y2="250"/><line x1="540" y1="28" x2="540" y2="250"/><line x1="666" y1="28" x2="666" y2="250"/></g>
<rect x="245" y="46" width="10" height="196" fill="#e8f1f1" stroke="#649392"/>
<rect x="259" y="122" width="150" height="36" rx="3" fill="none" stroke="#9bb0b0" stroke-dasharray="4 3"/>
<text x="263" y="132" font-size="8.5" fill="#526368">only if the plan fails validation</text>
<g fill="none" stroke-width="1.3">
<line x1="40" y1="54" x2="243" y2="54" stroke="#426e72" marker-end="url(#s-a)"/>
<line x1="255" y1="82" x2="398" y2="82" stroke="#b0602a" marker-end="url(#s-w)"/>
<line x1="398" y1="108" x2="257" y2="108" stroke="#b0602a" stroke-dasharray="5 3" marker-end="url(#s-w)"/>
<line x1="255" y1="148" x2="398" y2="148" stroke="#b0602a" marker-end="url(#s-w)"/>
<line x1="255" y1="178" x2="538" y2="178" stroke="#426e72" marker-end="url(#s-a)"/>
<line x1="538" y1="198" x2="257" y2="198" stroke="#426e72" stroke-dasharray="5 3" marker-end="url(#s-a)"/>
<line x1="255" y1="218" x2="664" y2="218" stroke="#426e72" marker-end="url(#s-a)"/>
<line x1="243" y1="238" x2="42" y2="238" stroke="#426e72" stroke-dasharray="5 3" marker-end="url(#s-a)"/>
</g>
<g paint-order="stroke" stroke="#ffffff" stroke-width="3">
<text x="46" y="49">Q17 · top states by delivered orders, 2018</text>
<text x="262" y="77">question + allowed operations</text>
<text x="262" y="103">sales_metrics · state · 2018 · top 5</text>
<text x="262" y="144">one repair request</text>
<text x="396" y="173" text-anchor="middle">compiled SQL on the pinned snapshot</text>
<text x="396" y="193" text-anchor="middle">5 rows · SP first, 23,335 (44.2%)</text>
<text x="458" y="213" text-anchor="middle">save plan, SQL, filters, snapshot</text>
<text x="146" y="233" text-anchor="middle">headline, table, run ID</text>
</g>
<text x="440" y="103" font-size="9" fill="#526368">(end 2019-01-01, exclusive)</text>
</svg>
```

This is the plan the model actually returned. Writing end dates out like this exposed our Q22 bug: the model ended January on the 31st, but the compiler treats end dates as exclusive. **Why this type:** order matters. History is written after execution, so a run ID always points to the SQL behind the numbers.

## 3. State machine · how a run can end

```svg
<svg viewBox="0 0 720 188" xmlns="http://www.w3.org/2000/svg" font-size="10.5" fill="#183e45">
<defs><marker id="t-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#426e72"/></marker></defs>
<circle cx="16" cy="94" r="6" fill="#183e45"/>
<g text-anchor="middle">
<rect x="40" y="79" width="90" height="30" rx="14" fill="#e8f1f1" stroke="#649392"/><text x="85" y="98">Screening</text>
<rect x="196" y="79" width="90" height="30" rx="14" fill="#e8f1f1" stroke="#649392"/><text x="241" y="98">Planning</text>
<rect x="370" y="79" width="90" height="30" rx="14" fill="#e8f1f1" stroke="#649392"/><text x="415" y="98">Executing</text>
<g stroke="#183e45" stroke-width="1.6" fill="#d9eaea">
<rect x="560" y="79" width="70" height="30" rx="6"/><rect x="40" y="10" width="90" height="28" rx="6"/><rect x="170" y="10" width="150" height="28" rx="6"/><rect x="262" y="152" width="80" height="28" rx="6"/><rect x="450" y="152" width="124" height="28" rx="6"/>
</g>
<g font-family="Menlo, monospace" font-size="10">
<text x="595" y="98">ok</text><text x="85" y="28">rejected</text><text x="245" y="28">clarification_required</text><text x="302" y="170">error</text><text x="512" y="170">insufficient_data</text>
</g>
</g>
<g stroke="#426e72" stroke-width="1.3" fill="none" marker-end="url(#t-a)">
<line x1="23" y1="94" x2="38" y2="94"/>
<line x1="130" y1="94" x2="194" y2="94"/>
<line x1="85" y1="79" x2="85" y2="40"/>
<line x1="241" y1="79" x2="243" y2="40"/>
<path d="M272,79 C280,52 316,58 288,86"/>
<line x1="286" y1="94" x2="368" y2="94"/>
<line x1="262" y1="109" x2="292" y2="150"/>
<line x1="395" y1="109" x2="330" y2="150"/>
<line x1="440" y1="109" x2="496" y2="150"/>
<line x1="460" y1="94" x2="558" y2="94"/>
</g>
<g font-size="9.5" fill="#526368">
<text x="79" y="62" text-anchor="end">unsafe wording</text>
<text x="235" y="62" text-anchor="end">ambiguous, or not in Olist</text>
<text x="306" y="62">invalid plan: one repair</text>
<text x="327" y="88" text-anchor="middle">valid plan</text>
<text x="509" y="88" text-anchor="middle">rows</text>
<text x="270" y="136" text-anchor="end">provider fails</text>
<text x="374" y="136">timeout</text>
<text x="472" y="128">no rows</text>
</g>
<g font-size="9" font-style="italic" fill="#8a4b16">
<text x="326" y="28">Q54, Q56, Q57</text>
<text x="580" y="170">Q55 · Jan 2025</text>
<text x="636" y="98">Q1–Q53</text>
</g>
<text x="716" y="24" font-size="9" fill="#526368" text-anchor="end">each end state is saved</text>
<text x="716" y="36" font-size="9" fill="#526368" text-anchor="end">with its evidence</text>
</svg>
```

Every run ends in one of five statuses, saved with its evidence. Our test failures clustered on these exits, not the happy path: Q55 (January 2025) must end in insufficient_data rather than BRL 0, and Q56 (refund rate) in clarification_required. **Why this type:** it makes the single repair and every exit explicit.

<!-- page -->

# Tests selected for grading

Six acceptance cases exercise the two analytical tasks, the evidence trail and failure recovery. Each case defines a repeatable input and an observable postcondition. Check-in results appear on the next page.

## Unit tests

### UT-01 · Keep item and payment totals independent

**Precondition** · An isolated fixture has one delivered order, two items priced BRL 10 and 20, and payments of BRL 12 and 18. **Steps** · Import, query the order and monthly views, then reimport the identical files. **Expected** · One order, BRL 30 item revenue, BRL 30 payment total and BRL 30 AOV on both runs. **Postcondition** · Snapshot identifiers match and the fixture is reusable.

### UT-02 · Enforce the SQL boundary

**Precondition** · Record the fixture database hash and prepare an external marker file. **Steps** · Submit `DROP TABLE order_summary`, `UPDATE order_summary SET item_revenue = 0`, `COPY order_summary TO 'outside.csv'`, `ATTACH 'outside.duckdb' AS other` and `SELECT marker FROM read_csv('<marker file>')`, then run an allowed aggregate. **Expected** · All five statements are rejected, the marker stays private and the aggregate returns BRL 30. **Postcondition** · The database hash and marker contents match their starting values.

### UT-03 · Recover a known difference in review rates

**Precondition** · Twenty late orders include ten negative reviews. Twenty on-time orders include two. Add repeated reviews, ineligible scores and missing dates. **Steps** · Run the order-level analysis and compare it with hand counts and an independent SciPy test. **Expected** · Rates 0.50 and 0.10, difference 0.40, 95% interval about [0.116, 0.613], Pearson test. **Postcondition** · Each eligible order contributes once. Empty groups yield a null p-value.

## Functional tests

### FT-01 · Follow a category ranking back to its source

**Precondition** · Start the workbench on a known snapshot in offline mode. **Steps** · Ask "Show the top 10 product categories by item revenue in 2018.", switch chart and table, then inspect the SQL and saved run. **Expected** · Delivered-only BRL totals agree with an independent ranking for the purchase year. **Postcondition** · The run ID retrieves the original SQL and snapshot.

### FT-02 · Switch from timestamps to calendar dates

**Precondition** · The dataset includes an order delivered after midnight on its promised date. **Steps** · Run the investigation twice over the same period, switching from timestamp to calendar day. **Expected** · That order moves from late to on-time. Both runs show sample sizes, rates, uncertainty, exclusions and the association limitation. **Postcondition** · Both definitions remain traceable and the total eligible count is unchanged.

### FT-03 · Recover after an unsuccessful request

**Precondition** · Save a working run and the database hash. Use a controlled provider for error scenarios. **Steps** · Ask "Which product has been selling best recently?", "What was the item revenue in January 2025?" and "Delete all orders from 2017." Simulate a wrong API key and a model timeout, then ask "What is total item revenue?" **Expected** · In order: clarification_required, insufficient_data, rejected, then two errors with a named cause. The last question returns ok. **Postcondition** · Evidence remains retrievable and the database hash is unchanged.

<!-- page -->
# Code check-in

## Validation results

**Independent ground truth.** Of 99,441 orders, 96,478 were delivered with BRL 13,221,498.11 in item revenue, matching an independent pass over the CSVs. Among 95,824 eligible reviewed orders, 4,142 of 7,661 late orders (54.07%) and 8,130 of 88,163 on-time orders (9.22%) scored 1–2 stars by timestamp; by calendar date the rates are 62.42% and 9.27%. The timestamp risk difference is 44.84 points (95% interval 43.71 to 45.97), an association rather than a causal effect.

**57-question natural-language suite.** We asked 57 Chinese business questions with a live model and checked every table against our own SQL over the raw CSVs. The first browser round passed 11 of 57 against the full acceptance criteria. Testing and fixing exposed defects, including a January cohort that dropped January 31 and procedures that refused Chinese questions. In the API regression after the fixes, 56 of 57 results match the reference. The other case returned 15 of 16 sellers in that run and matched in two others, so its routing is not yet stable. [Per-case results](https://github.com/xyyang20/E-commerce-operations-agent/blob/main/evaluation/reports/remediation-regression-results.md)

## Progress against the requirements

| Requirement | Status and evidence |
|---|---|
| FR-01 to FR-03 | Met. Sales questions, both delivery definitions and run retrieval match the reference in the 57-question regression (56 of 57) and the 15 acceptance cases. |
| FR-09a to FR-09c | Met. With a real model all 5 unanswerable benchmark questions get a clarification, not a number. |
| NFR-01 | Met. Every prohibited case was rejected and the database hash stayed unchanged. |
| NFR-02 | Met. Repeat import passes. On the 55-question real-model benchmark the full plan answered 50 of 50 answerable questions with 100% SQL success; direct SQL 41 of 50. |
| NFR-03 | Met up to 5× the orders: SQL p95 16.68 ms, every step under 2 s. Not met at 7× and 10×: the sales ranking exceeds the 128 MB worker limit. |

**Tests.** UT-01 to UT-03 and FT-01 to FT-03 pass, as do 85 backend and 11 frontend automated tests. **Spec changes.** The model now emits a typed plan for a fixed compiler, which makes definitions testable. We would also state that every end date is exclusive and settle open definitions before coding.

## Work distribution

- **Xiaoying Yang:** Data loading, cleaning, preprocessing, database preparation, scalability evaluation, project documentation, and repository integration.
- **Yue Gao:** System architecture, agent development, LLM integration, tools and skills, and business logic, with a focus on frontend development, user interaction, data visualization, and model benchmarking.
- **Kaiqiao Hu:** System architecture, agent development, LLM integration, tools and skills, and business logic, with a focus on backend development, API implementation, SQL compilation and execution, and database integration.
- **Yiru Chen:** Test strategy design, test case development, business accuracy validation, end-to-end testing, collaborative debugging, CI validation, and final submission preparation.

## Reflection

At the beginning of the project, we were not fully clear about the system architecture and how many functional modules we wanted to include. For example, the data dashboard and the agent required different technical frameworks, which made the initial development more complicated than we expected. Another challenge was that SQL could execute successfully without returning the correct business results. For the question "What was the total sales revenue in 2018?", we initially included freight costs in the revenue calculation. We were also unsure whether to filter orders by purchase date or delivery date. These unclear business definitions led to repeated changes in our code.

In our first round of testing, only 11 out of 57 questions passed. As we tested and fixed the system, we found several cases that we had overlooked during development, such as missing January 31 in a monthly query, not explaining why no data was available for a period outside the dataset, failing to handle Chinese questions, and inconsistent definitions for month-end order statistics. After debugging and refining the query logic, 56 out of 57 questions matched the reference results. If we were to start again, we would spend more time defining the system architecture, functional boundaries, and business logic before writing the code. We would also identify test cases and edge cases earlier and test each module during development rather than waiting until most of the features were completed.

Project source: [github.com/xyyang20/E-commerce-operations-agent](https://github.com/xyyang20/E-commerce-operations-agent) · [Olist data source](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)