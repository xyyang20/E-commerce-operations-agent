"""Write the per-case summary of the post-remediation API regression runs.

Reads the saved comparison files in this folder and the first-round verdicts in the
acceptance report. Run from the repository root:

    python evaluation/reports/evidence/build_regression_summary.py
"""

import json
import re
from collections import Counter
from pathlib import Path

E = Path(__file__).resolve().parent
ROOT = E.parents[2]
OUT = E.parent / "remediation-regression-results.md"

RUNS = [
    ("remediation-api", "Regression 1", "All 57 questions"),
    ("remediation-api-retry", "Retry", "The two cases that timed out in regression 1"),
    ("remediation-api-final", "Final regression", "All 57 questions"),
    ("remediation-api-seller-growth", "Single rerun", "ASK-24 only"),
]
NOTES = {
    "ASK-08": "Timed out in regression 1 and matched on the retry.",
    "ASK-15": "Matches the final-delivery-state variant of the reference. Whether the planning cutoff may use only "
              "orders delivered before August 1 is still an open definition.",
    "ASK-24": "The final regression returned 15 of the 16 reference sellers: the model routed the question to the "
              "seller-growth skill, whose SQL has a fixed LIMIT 15. Regression 1 and the single rerun used the typed "
              "plan and returned all 16.",
    "ASK-43": "Timed out in regression 1 and matched on the retry.",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run_window(folder):
    stamps = sorted(
        load(p)["response"]["created_at"] for p in (E / folder).glob("ASK-*.json") if "response" in load(p)
    )
    return stamps[0][:16].replace("T", " "), stamps[-1][11:16]


def cell(result):
    if result is None:
        return "not run"
    text = result["comparison"]
    if result["comparison"] != "match" and result["detail"]:
        text += f" ({result['detail']})"
    return text


def main():
    report = (E.parent / "acceptance-test-report.md").read_text(encoding="utf-8")
    first = dict(re.findall(r"^\| \[(ASK-\d{2})\]\(#ask-\d{2}\) \| ([A-Z ]+) \|", report, re.M))
    spec = (ROOT / "tests/ask_agent_natural_language_query_test_cases.md").read_text(encoding="utf-8")
    titles = dict(re.findall(r"^### (ASK-\d{2}) ([^\n]+)$", spec, re.M))
    compare = {folder: load(E / folder / "comparison.json") for folder, _, _ in RUNS}
    results = {folder: c["results"] for folder, c in compare.items()}
    cases = sorted(titles)
    assert len(cases) == len(first) == 57 and set(results["remediation-api"]) == set(results["remediation-api-final"]) == set(cases)

    final = results["remediation-api-final"]
    one = results["remediation-api"]
    final_counts = Counter(r["comparison"] for r in final.values())
    one_counts = Counter(r["comparison"] for r in one.values())
    first_counts = Counter(first.values())
    improved = sum(first[c] != "PASS" and final[c]["comparison"] == "match" for c in cases)
    model = load(E / "remediation-api-final" / "environment.json")["mode"]["model"]
    snapshot = load(E / "remediation-api-final" / "environment.json")["snapshot"]

    doc = [
        "# Regression results after remediation",
        "",
        f"**In the final API regression, {final_counts['match']} of 57 results match the independent reference.** "
        f"The first browser round passed {first_counts['PASS']} of 57. Of the {57 - first_counts['PASS']} cases that "
        f"did not pass the first round, {improved} match in the final regression.",
        "",
        "This page lists every case. It is generated from the saved comparison files by "
        "[build_regression_summary.py](evidence/build_regression_summary.py). "
        "[First-round acceptance report](acceptance-test-report.md) · [Root-cause analysis](root-cause-analysis.md) · "
        "[Remediation plan](remediation-plan.md)",
        "",
        "## What the two figures measure",
        "",
        "The first round and the regression use different checks, so 11 of 57 and "
        f"{final_counts['match']} of 57 are not the same measurement taken twice.",
        "",
        "| | First round | Regression after remediation |",
        "|---|---|---|",
        "| Entry point | Real browser, Ask the agent → Custom question | HTTP API only |",
        "| Check | Reviewer verdict against the full acceptance criteria: figures, required fields, charts, "
        "explanations and export precision | Automated comparison of status, scope and figures with the independent "
        "CSV reference |",
        "| Result | PASS, FAIL or NEEDS CLARIFICATION | match or mismatch |",
        "",
        "A match means the returned rows and figures equal the reference computed from the raw CSVs, or, for the four "
        "boundary questions ASK-54 to ASK-57, that the agent declined with the expected status and reasons. A match "
        "does not cover the browser display, charts or the wording of the explanation. Human review of the regression "
        "results is still pending.",
        "",
        "## Runs",
        "",
        "All runs used the model `" + model + "` on Olist v2 snapshot `" + snapshot + "`, on November 23, 2026 (UTC). "
        "The questions were submitted in Chinese.",
        "",
        "| Run | Started | Ended | Scope | Match | Mismatch |",
        "|---|---|---|---|---:|---:|",
    ]
    for folder, label, scope in RUNS:
        start, end = run_window(folder)
        counts = Counter(r["comparison"] for r in results[folder].values())
        doc.append(f"| [{label}](evidence/{folder}/comparison.json) | {start} | {end} | {scope} | "
                   f"{counts['match']} | {counts['mismatch']} |")
    doc += [
        "",
        f"Regression 1 matched {one_counts['match']} of 57. Its two mismatches were model timeouts, and both cases "
        "matched when retried three minutes later. The final regression ran one hour later and matched "
        f"{final_counts['match']} of 57.",
        "",
        "## Known limits",
        "",
        "- **ASK-24 is not stable.** " + NOTES["ASK-24"] + " The result depends on which route the model picks.",
        "- **ASK-15 depends on an open definition.** It m" + NOTES["ASK-15"][1:],
        "- **The regression predates the last code edits.** The source hashes recorded with the final regression show "
        "that `agent.py`, `model.py`, `api.py` and `advanced_analytics.py` changed afterwards. The regression has not "
        "been rerun on the current code.",
        "- **One run per case.** Apart from the retries listed above, each case was run once per regression, so these "
        "results do not measure run-to-run variation.",
        "",
        "## Per-case results",
        "",
        "| Case | Question | First round | Regression 1 | Final regression | Final status | Note |",
        "|---|---|---|---|---|---|---|",
    ]
    for case in cases:
        doc.append(f"| {case} | {titles[case]} | {first[case]} | {cell(one[case])} | {cell(final[case])} | "
                   f"{final[case]['status']} | {NOTES.get(case, '')} |")
    doc += [
        "",
        "The request ID of every run is in the linked comparison file, and the full request and response for each "
        "case are in the same folder as `ASK-NN.json`.",
    ]
    OUT.write_text("\n".join(doc) + "\n", encoding="utf-8")
    print(f"first round {dict(first_counts)} | regression 1 {dict(one_counts)} | final {dict(final_counts)} | "
          f"first-round non-pass now matching {improved}")


if __name__ == "__main__":
    main()
