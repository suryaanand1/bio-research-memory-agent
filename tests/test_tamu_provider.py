"""Offline checks for the campus gateway configuration; no network requests."""
import anthropic
import httpx2
import pytest

from common import llm


def test_tamu_client_ignores_personal_key(monkeypatch):
    monkeypatch.setattr(llm, "PROVIDER", "tamu")
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setenv("TAMU_BILL_TO", "example@tamu.edu")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "personal-key-must-not-be-used")

    def forbidden_request(request):
        pytest.fail("The configuration test must not contact a server")

    monkeypatch.setattr(
        anthropic, "DefaultHttpxClient",
        lambda **kwargs: httpx2.Client(
            transport=httpx2.MockTransport(forbidden_request), **kwargs
        ),
    )
    client = llm.get_client()
    try:
        assert str(client.base_url).rstrip("/") == llm.TAMU_ENDPOINT
        assert client.default_headers["Authorization"] == "Bearer example@tamu.edu"
        assert client.api_key is None
        assert client.max_retries == 0
        assert not client._client.follow_redirects
    finally:
        client.close()


def test_tamu_requires_institutional_identity(monkeypatch):
    monkeypatch.setattr(llm, "PROVIDER", "tamu")
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setenv("TAMU_BILL_TO", "example@gmail.com")
    with pytest.raises(ValueError, match="TAMU_BILL_TO"):
        llm.get_client()
