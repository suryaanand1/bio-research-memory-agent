"""Check the TAMU model catalog; optionally make one small structured tool call."""
import argparse
import os
import urllib.request
import json

from common.llm import LLM, Usage, MODEL, PROVIDER, TAMU_ENDPOINT


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool-test", action="store_true",
                        help="make one inference call against the campus allowance")
    args = parser.parse_args()
    bill_to = os.environ.get("TAMU_BILL_TO", "").strip()
    if PROVIDER != "tamu" or not bill_to.lower().endswith("@tamu.edu"):
        parser.error("Set AGENT_PROVIDER=tamu and TAMU_BILL_TO to your authorized TAMU email")
    request = urllib.request.Request(
        TAMU_ENDPOINT + "/v1/models", headers={"Authorization": f"Bearer {bill_to}"}
    )
    opener = urllib.request.build_opener(NoRedirect)
    with opener.open(request, timeout=30) as response:
        catalog = json.load(response)
    ids = {model["id"] for model in catalog["data"]}
    print(f"Gateway catalog: {len(ids)} models; {MODEL}: {'available' if MODEL in ids else 'not listed'}")
    if MODEL not in ids:
        raise SystemExit("Requested model unavailable; no substitute selected.")
    if not args.tool_test:
        return
    usage = Usage()
    result = LLM(usage).create(
        "preflight", max_tokens=64,
        messages=[{"role": "user", "content": "Call confirm_gateway with status ok."}],
        tools=[{"name": "confirm_gateway", "description": "Confirm structured tool output.",
                "input_schema": {"type": "object", "properties": {"status": {"type": "string", "enum": ["ok"]}},
                                 "required": ["status"]}}],
        tool_choice={"type": "tool", "name": "confirm_gateway"},
    )
    passed = any(b.type == "tool_use" and b.name == "confirm_gateway" and b.input == {"status": "ok"}
                 for b in result.content)
    print(f"Structured tool call: {'PASS' if passed else 'FAIL'}; token usage: {usage.total()}")
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
