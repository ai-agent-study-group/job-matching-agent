import re
from unittest.mock import Mock

from fastapi import FastAPI

import observability


def test_configure_logfire_without_token_does_not_send(monkeypatch):
    configure = Mock()
    instrument_pydantic_ai = Mock()
    instrument_httpx = Mock()
    suppress_scopes = Mock()
    monkeypatch.setattr(observability.logfire, "configure", configure)
    monkeypatch.setattr(observability.logfire, "instrument_pydantic_ai", instrument_pydantic_ai)
    monkeypatch.setattr(observability.logfire, "instrument_httpx", instrument_httpx)
    monkeypatch.setattr(observability.logfire, "suppress_scopes", suppress_scopes)

    observability.configure_logfire()

    configure.assert_called_once_with(
        service_name="job-matching-agent",
        send_to_logfire="if-token-present",
    )
    instrument_pydantic_ai.assert_called_once_with(include_content=False)
    instrument_httpx.assert_called_once_with(
        capture_request_body=False,
        capture_response_body=False,
    )
    suppress_scopes.assert_called_once_with("fastmcp", "mcp-python-sdk")


def test_fastapi_instrumentation_drops_parsed_request_arguments(monkeypatch):
    instrument = Mock()
    monkeypatch.setattr(observability.logfire, "instrument_fastapi", instrument)

    app = FastAPI()
    observability.instrument_fastapi(app)

    mapper = instrument.call_args.kwargs["request_attributes_mapper"]
    assert mapper(Mock(), {"values": {"body": {"resume_text": "private"}}}) == {}


def test_fastapi_instrumentation_skips_only_the_mcp_endpoint(monkeypatch):
    instrument = Mock()
    monkeypatch.setattr(observability.logfire, "instrument_fastapi", instrument)

    observability.instrument_fastapi(FastAPI())

    pattern = instrument.call_args.kwargs["excluded_urls"]
    assert re.search(pattern, "https://api.example.com/mcp")
    assert not re.search(
        pattern, "https://api.example.com/.well-known/oauth-protected-resource/mcp"
    )
    assert not re.search(pattern, "https://api.example.com/api/search")
