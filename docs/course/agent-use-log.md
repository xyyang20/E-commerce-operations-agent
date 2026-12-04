# Agent-use log

DSC 200 · Milestone 3 · E-commerce Operations Agent

This log is about the AI tools we used while building the project. The language model inside the product is a different thing and is tested in `docs/verification.md`.

## Yue Gao

I used Claude Code (the desktop app, which can run commands and open a browser) for the work below. For each task I list how I checked what it did.

| What I used it for | How I checked the result |
|---|---|
| Setting up the environment and the model configuration, running the tests and the real-model benchmark | Read the command output and compared the counts with the reports in the repository |
| Renaming the ten analysis skills for marketplace operators in the backend, frontend, tests and docs | I turned down its first set of names and approved the second before any file changed. Ran the tests and looked at the page in a browser |
| Moving the instructor's M2 feedback into the course brief and the PRD (ranking, FR-09, concrete test inputs) | Compared each edit with the instructor's comments. Re-rendered the PDF and checked it was still four pages |
| Listing the spec changes since M2 | Checked each row against the text of the M2 PDF we submitted and the git history. Three rows had to be corrected (case 2) |
| Writing `scripts/scaling_benchmark.py` and running it from 1× to 20× | The row counts in the import audit equal N times the source. Reproduced the size that failed by hand in DuckDB |
| Drafting the presentation outline, the diagrams, the final report and this log | Traced every number to a report file in the repository |

I did not use it for the Reflection section of the course brief or for the peer evaluation.

### When it was wrong

**Case 1.** I asked whether the instructor's M2 feedback had been addressed. The agent answered that the Newcombe–Wilson interval and Fisher's exact test, which the instructor had praised, were still in the current brief. A search of `project-update.md` showed they were not. They were only in the "Definitions and rules" section of the M2 PDF. FR-02 names them now.

**Case 2.** Its first draft of the spec-change list described the M2 spec without reading it. Three rows were wrong. It said M2's FR-02 required "a test and an interval", but the M2 text says "the delivery comparison, inference and exclusions". It said FT-01 gave no input, but FT-01 did ask for the ten highest-revenue categories in 2018. It said the M2 plan had no filters, but it had state, category and delivery-group filters. This came out when the rows were compared with the extracted text of the PDF and with the plan schema in the November 19 commit. The rows were fixed before the list was merged.

**Case 3.** There were two copies of the repository on my laptop. The agent renamed the skills in the older one, and the running app did not change. The browser still showed the old names, and `git remote -v` showed that the edited copy pointed at the old repository. The edits were redone in the right copy.

<!-- page -->

**Case 4.** The first version of the scaling script assumed the sales question always returns ten rows, and it crashed at 10×. The cause was not obvious from the crash. Running the compiled SQL directly with the worker's settings gave DuckDB's out-of-memory error at 128 MB and a normal result at 256 MB. The script now records the failure as a result, and the report says the memory budget is not met at 7× and 10×.

**Case 5.** I wanted other people to open the running app through a link. The agent suggested the local network or a tunnel. Neither worked: the tunnel returned 400 and 502. The API only accepts requests whose Host header is local, which is what NFR-04 specifies. We kept the restriction.

Cases 1 and 2 are the same kind of mistake: the agent stated what a document says, and the document did not say it. Code changes were easier to check because the tests and the browser gave a direct answer. Since then I ask for the file and line behind any claim about the spec.
