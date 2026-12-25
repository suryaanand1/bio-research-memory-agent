"""Thin wrapper around the Anthropic client that counts tokens per category (agent vs pipeline)."""
import os
import re
import threading
import anthropic
from dotenv import load_dotenv

load_dotenv()
PROVIDER = os.environ.get("AGENT_PROVIDER", "anthropic")
TAMU_ENDPOINT = "https://gateway.api.tamu.ai"
MODEL = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")
_client = None
_client_lock = threading.Lock()


def get_client():
    global _client
    with _client_lock:
        if _client is None:
            if PROVIDER == "tamu":
                bill_to = os.environ.get("TAMU_BILL_TO", "").strip()
                if not re.fullmatch(r"[^@\s]+@tamu\.edu", bill_to, re.IGNORECASE):
                    raise ValueError("Set TAMU_BILL_TO to your authorized NetID@tamu.edu")
                # Explicit bearer identity; Cloudflare One supplies network authentication.
                # Do not fall back to a personal key or follow redirects.
                _client = anthropic.Anthropic(
                    base_url=TAMU_ENDPOINT, auth_token=bill_to, max_retries=0,
                    http_client=anthropic.DefaultHttpxClient(follow_redirects=False),
                )
            elif PROVIDER == "anthropic":
                _client = anthropic.Anthropic(max_retries=6)
            else:
                raise ValueError("AGENT_PROVIDER must be tamu or anthropic")
        return _client


class Usage:
    def __init__(self):
        self._lock = threading.Lock()
        self.by_tag = {}

    def add(self, tag, tin, tout):
        with self._lock:
            d = self.by_tag.setdefault(tag, {"in": 0, "out": 0, "calls": 0})
            d["in"] += tin
            d["out"] += tout
            d["calls"] += 1

    def total(self):
        return {"in": sum(d["in"] for d in self.by_tag.values()),
                "out": sum(d["out"] for d in self.by_tag.values()),
                "calls": sum(d["calls"] for d in self.by_tag.values())}


class LLM:
    def __init__(self, usage: Usage):
        self.usage = usage

    def create(self, tag: str, **kw):
        resp = get_client().messages.create(model=MODEL, **kw)
        self.usage.add(tag, resp.usage.input_tokens, resp.usage.output_tokens)
        return resp

