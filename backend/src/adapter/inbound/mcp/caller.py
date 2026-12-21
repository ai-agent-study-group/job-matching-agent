"""MCP 요청에서 부른 쪽 읽기: 부른 사람, 앱 이름, 채팅 id. 앱마다 다른 _meta 형식은 이 파일만 앎."""

from dataclasses import dataclass
from typing import Any, Self

from fastmcp.server.dependencies import get_access_token, get_http_headers
from fastmcp.server.middleware import MiddlewareContext

# 앱마다 _meta에 채팅 id를 넣는 항목 이름. MCP 표준에 정해진 이름이 없어 앱마다 다름.
# claude.ai 것만 우리 서버 기록으로 확인함. 나머지는 PostHog가 실제 MCP 호출을 재서 정리한 자료
CONVERSATION_KEYS = (
    "com.anthropic/session",  # claude.ai, Claude Code
    "openai/session",  # ChatGPT
    "gen_ai.conversation.id",  # Cursor
    "sessionId",  # Codex
    "vscode.conversationId",  # VS Code
)


@dataclass(frozen=True)
class Caller:
    """도구를 부른 쪽: 부른 사람(로그인 토큰의 sub), 앱 이름, 채팅 id."""

    user: str | None
    app: str | None
    # 이름에 session이 들어가면 Logfire가 값을 가려서 conversation으로 남김
    conversation: str | None

    @classmethod
    def of(cls, context: MiddlewareContext) -> Self:
        """요청의 로그인 토큰, _meta, 헤더에서 읽음."""
        meta = _meta(context)
        # 목록에서 처음 찾은 항목의 값. 하나도 없으면 None
        conversation = next((meta[key] for key in CONVERSATION_KEYS if key in meta), None)
        return cls(user=_user(), app=_app(meta), conversation=conversation)

    @property
    def key(self) -> str:
        """질문을 묶는 기준: 채팅 id, 없으면 부른 사람 + 앱."""
        return self.conversation or f"{self.user} {self.app}"


def _meta(context: MiddlewareContext) -> dict[str, Any]:
    """요청에 실려 온 _meta. 없으면 빈 dict."""
    request = context.fastmcp_context.request_context if context.fastmcp_context else None
    return (request.meta if request else None) or {}


def _user() -> str | None:
    """부른 사람: 로그인 토큰의 sub. 검색 agent처럼 서버 안에서 부르면 토큰이 없어 None."""
    token = get_access_token()
    return token.claims.get("sub") if token else None


def _app(meta: dict[str, Any]) -> str | None:
    """부른 앱: _meta의 앱 이름 (예: claude-code). 없으면 HTTP 요청의 User-Agent (예: Claude-User)."""
    name = (meta.get("io.modelcontextprotocol/clientInfo") or {}).get("name")
    return name or get_http_headers().get("user-agent")
