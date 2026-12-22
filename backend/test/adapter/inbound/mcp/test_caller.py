"""MCP 호출자: 도구를 부른 앱 이름 읽기."""

from adapter.inbound.mcp import caller


def test_app_falls_back_to_user_agent(monkeypatch):
    """_meta에 앱 이름이 없으면 HTTP 요청의 User-Agent를 앱 이름으로 쓴다.

    목적: 앱 이름을 _meta에 넣지 않는 앱도 앱별로 나눠 보게 함.
    기대 결과: _meta에 이름이 있으면 그 이름(claude-code), 없으면 User-Agent(Claude-User).
    """
    monkeypatch.setattr(caller, "get_http_headers", lambda: {"user-agent": "Claude-User"})
    client_info = {"io.modelcontextprotocol/clientInfo": {"name": "claude-code"}}

    assert caller._app(client_info) == "claude-code"
    assert caller._app({}) == "Claude-User"
