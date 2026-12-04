# Agent-use log

DSC 200 · Milestone 3 · E-commerce Operations Agent

This log covers the AI coding agent used during development. The language model inside the product is a separate matter and is evaluated in the [verification record](../verification.md).

> **Team: add before submitting.** The entries below are the sessions recorded by Yue Gao (Claude Code). Add the tools the other members used, what for, and any case of your own where the agent was wrong.

## Tools and what they were used for

| Tool | Used for | How the output was checked |
|---|---|---|
| Claude Code (desktop app, agent with shell and browser access) | Setting up the environment and model configuration; running the test suites and the real-model benchmark | Read the command output; compared counts with the committed reports |
| Claude Code | Renaming the ten analysis skills for marketplace operators across backend, frontend, tests and docs | We rejected the first set of names and approved the second before any file changed; backend and frontend tests after the change; opened the page in a browser |
| Claude Code | Syncing instructor feedback into the course brief and PRD (requirement ranking, FR-09, concrete test inputs) | Compared each edit with the instructor's comments; re-rendered the PDF and checked it is still four pages |
| Claude Code | Listing spec changes since M2 | Each row was checked against the text of the submitted M2 PDF and the git history; three rows were corrected (see below) |
| Claude Code | Writing `scripts/scaling_benchmark.py` and running it from 1× to 20× | Row counts in the import audit match N × the source; a failing size was reproduced by hand with DuckDB |
| Claude Code | Drafting the presentation outline, diagrams, final report and this log | Every number traced to a report file in the repository; the team edited the text |
| `deepseek-flash` through the product's own adapter | The model under test in the 55-question benchmark | Results compared with independent reference SQL by `commerce/benchmark.py` |

What the agent was not used for: the Reflection section of the course brief and the peer evaluations were written by the students.

## Cases where the agent was wrong

**1. It said the brief already named the statistical methods. It did not.** While checking the instructor's M2 feedback, the agent reported that the Newcombe–Wilson interval and Fisher's exact test, which the instructor had praised, were stated in the current brief. We asked it to point to the line. A search of `project-update.md` found the methods only in the M2 PDF's "Definitions and rules" section, not in the brief. FR-02 now names them. *How we found out:* asked for the location and searched the file instead of accepting the summary.

**2. The first draft of the spec-change list described the M2 spec from memory.** Three rows were wrong: it said M2's FR-02 required "a test and an interval" (the M2 text says "the delivery comparison, inference and exclusions"), that FT-01 gave no input (it did name the ten highest-revenue categories in 2018), and that the M2 plan had no filters (it had state, category and delivery-group filters). *How we found out:* extracted the text of the submitted PDF and compared the plan schema at the November 19 commit with the current one, then corrected the rows before the list was merged.

<!-- page -->

**3. It edited the wrong checkout.** Two copies of the repository were on the same machine. The agent renamed the skills in the older copy, and the running app showed no change. *How we found out:* the browser still showed the old names; `git remote -v` showed the edited copy pointed at the old repository. The edits were redone in the right copy.

**4. The scaling script assumed every query succeeds.** The first version asserted that the sales question returns ten rows and crashed at 10×. The agent's first guess could have been a bug in the data replication. Running the compiled SQL directly under the worker's settings showed DuckDB's out-of-memory error at 128 MB and success at 256 MB. The script now records the failure as a result, and the report states that the memory budget is not met at 7× and 10×. *How we found out:* reproduced the failure outside the agent pipeline with one variable changed.

**5. Advice that did not work.** The agent suggested sharing the local app over the LAN or a tunnel. Both failed because the service accepts only requests whose Host header is local, which is the documented behaviour of NFR-04. *How we found out:* the tunnel returned 400 and 502; reading the API's host check explained it. We kept the restriction.

## What we take from this

The agent's summaries of documents were the least reliable output: cases 1 and 2 are both statements about what a file says that the file did not support. Its code changes were easier to check, because tests and a browser gave a direct answer. We now ask for the file and line behind any claim about the spec, and we rerun the checks ourselves before a merge.
