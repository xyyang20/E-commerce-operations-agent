"""Send the unchanged ASK cases to an isolated model-backed loopback API."""

import argparse
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[3]


def read(url, question=None):
    request = Request(url)
    if question is not None:
        request.add_header("Content-Type", "application/json")
        request.data = json.dumps({"question": question, "language": "en"}, ensure_ascii=False).encode()
    with urlopen(request, timeout=130) as response:
        return response.status, json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 5))
    parser.add_argument("--cases", type=int, nargs="*", default=[])
    args = parser.parse_args()
    assert urlsplit(args.base).hostname in ("127.0.0.1", "localhost")
    spec = (ROOT / "tests/ask_agent_natural_language_query_test_cases.md").read_text(encoding="utf-8")
    original = (ROOT / "tests/ask_agent_natural_language_query_tests.md").read_text(encoding="utf-8")
    cases = re.findall(r"^### (ASK-\d{2}) [^\n]*\n\n\*\*Test Input\*\*\s*\n> ([^\n]+)", spec, re.M)
    assert len(cases) == 57 and [q for _, q in cases] == re.findall(r"^\d+\. (.+)$", original, re.M)
    selected = {f"ASK-{n:02}" for n in args.cases}
    assert selected <= {k for k, _ in cases}
    args.output.mkdir(parents=True, exist_ok=True)
    _, config = read(args.base + "/api/config/status")
    _, catalog = read(args.base + "/api/catalog")
    assert config["mode"] == "model" and catalog["source"] == "olist"
    source_files = sorted((ROOT / "commerce").glob("*.py"))
    (args.output / "environment.json").write_text(json.dumps({
        "mode": config, "snapshot": catalog["snapshot"], "transport": "api_only", "workers": args.workers,
        "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files},
    }, indent=2) + "\n", encoding="utf-8")

    def run(case):
        case_id, question = case
        path = args.output / (case_id + ".json")
        if path.exists():
            raise FileExistsError(path)
        data = {"case_id": case_id, "question": question, "transport": "api_only"}
        try:
            http, body = read(args.base + "/api/query", question)
            data.update(http=http, response=body)
            _, replay = read(args.base + "/api/runs/" + body["request_id"])
            data["history_matches"] = replay == body
            evidence = body["evidence"]
            status = " ".join(str(x) for x in (body["status"], evidence.get("error_code"), evidence.get("plan", {}).get("operation") or evidence.get("skill_id"), len(body["table"])))
        except (HTTPError, OSError, ValueError, KeyError) as error:
            data.update(error_type=type(error).__name__, error_status=getattr(error, "code", None))
            status = data["error_type"]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(case_id, status, flush=True)
        return data

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        finished = list(pool.map(run, [case for case in cases if not selected or case[0] in selected]))
    errors = [x["case_id"] for x in finished if not x.get("history_matches")]
    print(f"{len(finished)} attempts, {len(errors)} transport or history failures", flush=True)


if __name__ == "__main__":
    main()
