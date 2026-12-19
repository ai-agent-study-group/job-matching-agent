"""MCP 도구 호출 기록: 도구 호출마다 Logfire span 하나. claude.ai 호출은 대화별로 묶음."""

from contextlib import nullcontext
from dataclasses import dataclass
from typing import Any

import logfire
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult
from logfire.propagate import ContextCarrier, attach_context

# 대화를 최근 1000개까지만 기억. 넘으면 가장 오래된 대화부터 지움
MAX_CONVERSATIONS = 1000

# claude.ai가 _meta에 넣어 보내는 대화 번호 (Anthropic 전용 항목)
CONVERSATION_KEY = "com.anthropic/session"


@dataclass
class _Conversation:
    """대화 줄의 위치와, 그 아래에서 마지막으로 연 도구 묶음 줄."""

    row: ContextCarrier
    tool: str | None = None
    group: ContextCarrier | None = None


class ToolCallLogging(Middleware):
    """도구 이름, 넘긴 값, 부른 사람, 앱, 대화 번호, 결과 수를 남기는 미들웨어.

    claude.ai 같은 외부 앱의 호출과 검색 agent가 서버 안에서 부르는 호출이 모두 지나감.
    도구가 오류를 내면 span에 그 오류가 같이 남음.
    """

    def __init__(self) -> None:
        # 대화 번호별 대화 줄과 마지막 도구 묶음 줄
        self._conversations: dict[str, _Conversation] = {}

    async def on_call_tool(self, context: MiddlewareContext, call_next: CallNext) -> ToolResult:
        tool = context.message.name
        meta = _meta(context)
        user = _user()
        app = _app(meta)
        conversation = meta.get(CONVERSATION_KEY)
        # claude.ai는 도구 호출마다 요청을 따로 보내서, 대화 줄 아래 도구 묶음 줄에 붙임.
        # 대화 번호가 없는 검색 agent 호출은 지금 요청(검색 요청) 아래에 그대로 붙음
        parent = (
            attach_context(self._group(conversation, tool, user, app))
            if conversation
            else nullcontext()
        )
        with (
            parent,
            logfire.span(
                "MCP tool call {tool}",
                tool=tool,
                arguments=context.message.arguments,
                user=user,
                app=app,
                # 이름에 session이 들어가면 Logfire가 값을 가려서 conversation으로 남김
                conversation=conversation,
            ) as span,
        ):
            # 목록에서 줄을 펼치지 않아도 결과 수나 오류가 보이게 줄 문장을 바꿈
            span.message = tool
            try:
                result = await call_next(context)
            except Exception as error:
                span.message = f"{tool} → 오류: {error}"
                raise
            # 목록을 돌려주는 도구(list_sources, search_jobs)만 {"result": [...]} 모양이라 개수를 셈
            found = (result.structured_content or {}).get("result")
            if isinstance(found, list):
                span.set_attribute("result_count", len(found))
                span.message = f"{tool} → {len(found)}개"
            return result

    def _group(
        self, conversation: str, tool: str, user: str | None, app: str | None
    ) -> ContextCarrier:
        """이 호출을 붙일 도구 묶음 줄의 위치. 같은 대화에서 도구가 바뀌면 새 묶음 줄을 만듦."""
        current = self._conversations.get(conversation)
        if current is None:
            # 대화 줄은 요청 아래가 아니라 맨 위 줄로 만듦
            with attach_context({}):
                row = _row(
                    "MCP conversation {conversation}",
                    conversation=conversation,
                    user=user,
                    app=app,
                )
            current = self._conversations[conversation] = _Conversation(row)
            if len(self._conversations) > MAX_CONVERSATIONS:
                self._conversations.pop(next(iter(self._conversations)))
        if current.group is None or current.tool != tool:
            with attach_context(current.row):
                current.group = _row("{tool}", tool=tool)
            current.tool = tool
        return current.group


def _row(template: str, **attributes: Any) -> ContextCarrier:
    """제목 줄 하나를 남기고, 나중에 그 아래에 줄을 붙일 수 있게 위치를 돌려줌."""
    with logfire.span(template, **attributes):
        return logfire.get_context()


def _meta(context: MiddlewareContext) -> dict[str, Any]:
    """요청에 실려 온 _meta. 없으면 빈 dict."""
    request = context.fastmcp_context.request_context if context.fastmcp_context else None
    return (request.meta if request else None) or {}


def _user() -> str | None:
    """부른 사람: 로그인 토큰의 sub. 검색 agent처럼 서버 안에서 부르면 토큰이 없어 None."""
    token = get_access_token()
    return token.claims.get("sub") if token else None


def _app(meta: dict[str, Any]) -> str | None:
    """부른 앱: _meta의 앱 이름 (예: Anthropic/ClaudeAI)."""
    return (meta.get("io.modelcontextprotocol/clientInfo") or {}).get("name")
