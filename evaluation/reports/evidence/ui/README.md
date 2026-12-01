# Browser acceptance evidence

The four `main-*` folders contain the first attempt for each case. The two `retry-timeout-*` folders contain a separate attempt for each first-run model timeout. Each Chrome process used an independent local browser profile and opened the served workbench at `/#ask`. The harness filled the visible Custom question composer, confirmed English and blank dates, pressed **Run analysis**, and captured the browser-generated `/api/query` request and response. No API submission was substituted for a browser action.

- `ASK-nn.json` contains the exact specification text, outbound request, HTTP and model outcome, DOM evidence for the results panel, rendered table, chart points or bars, SQL and diagnostic details, and the run ID. Some cases also have a screenshot.
- `ASK-nn.response.json` is the browser-captured response body.
- `verified-history/ASK-nn.json` is the byte-preserved independently retrieved copy from the read-only `/api/runs/{request_id}` endpoint. On early captures, Windows PowerShell misdecoded non-ASCII history text because the JSON response omitted a charset. Use the verified-history copy and `history_exact_json` in the index for the comparison.
- `verified-index.json` links the cases and verifies exact outbound text, status, run-history retrieval and equality, displayed SQL, and plotted values against the returned table. Matching rendered values verifies the presentation path. The independent CSV reference separately evaluates business accuracy.

The first attempt used up to four concurrent browser sessions. Timeouts were retried with up to two sessions. The retry keeps the exact input and product configuration while reducing concurrent workload. The first outcome is preserved.

Run from the repository root against an isolated, configured model-backed workbench on loopback. Google Chrome is required. The evidence directory label must be new for any overlapping case IDs. Windows PowerShell's process-only `RemoteSigned` policy runs the local harness file.

For later regressions, pass a separate `-OutputRoot` to capture files outside this archived run. Pass the same directory as the verifier's second argument. Trend captures record keyboard values for each visible series. SQL capture opens the named query evidence fold.

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\evaluation\reports\evidence\ui\run-ui.ps1 -Base http://127.0.0.1:18732 -Label main-example -First 1 -Last 14
.\.venv\Scripts\python.exe evaluation/reports/evidence/ui/verify-ui.py http://127.0.0.1:18732
```
