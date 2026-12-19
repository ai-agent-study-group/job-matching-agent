"""MCP 도구 호출 기록: 도구 호출마다 Logfire span 하나."""

from collections import Counter
from hashlib import sha256
from typing import Any

import logfire
from fastmcp.server.dependencies import get_access_token, get_http_headers
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult
from opentelemetry import trace

# 호출 번호를 세는 묶음을 최근 1000개까지만 기억. 넘으면 가장 오래된 묶음부터 지움
MAX_GROUPS = 1000

# claude.ai가 _meta에 넣어 보내는 대화 번호 (Anthropic 전용 항목)
CONVERSATION_KEY = "com.anthropic/session"


class ToolCallLogging(Middleware):
    """도구 이름, 넘긴 값, 부른 사람, 앱, 대화 번호, 결과 수, 호출 번호, 시도 횟수를 남기는 미들웨어.

    claude.ai 같은 외부 앱의 호출과 검색 agent가 서버 안에서 부르는 호출이 모두 지나감.
    도구가 오류를 내면 span에 그 오류가 같이 남음.
    """

    def __init__(self) -> None:
        # 묶음마다 도구별 호출 수. 묶음은 claude.ai 대화 번호, 없으면 요청 하나(trace)
        self._calls: dict[str, Counter[str]] = {}
        # 새 질문을 시작한 사람(sub). 다음 도구 호출에서 번호를 처음부터 다시 셈
        self._new_question: set[str] = set()

    async def on_discover(self, context: MiddlewareContext, call_next: CallNext) -> Any:
        # claude.ai는 질문마다 연결을 새로 열며 discover를 먼저 보냄. 다음 도구 호출부터 새 질문
        user = _log_request(context)
        if user:
            self._new_question.add(user)
        return await call_next(context)

    async def on_list_tools(self, context: MiddlewareContext, call_next: CallNext) -> Any:
        # 앱이 첫 도구 호출 직후에도 보내는 요청이라 질문 시작으로 보지 않고 기록만 함
        _log_request(context)
        return await call_next(context)

    async def on_call_tool(self, context: MiddlewareContext, call_next: CallNext) -> ToolResult:
        tool = context.message.name
        meta = _meta(context)
        user = _user()
        conversation = meta.get(CONVERSATION_KEY)
        number, attempt = self._count(conversation, user, tool)
        with logfire.span(
            "MCP tool call {tool}",
            tool=tool,
            arguments=context.message.arguments,
            user=user,
            app=_app(meta),
            # 이름에 session이 들어가면 Logfire가 값을 가려서 conversation으로 남김
            conversation=conversation,
            number=number,
            attempt=attempt,
            headers=_header_hashes(),
        ) as span:
            # 목록에서 줄을 펼치지 않아도 번호, 시도 횟수, 결과가 보이게 줄 문장을 바꿈
            title = f"MCP tool call #{number} {tool} {attempt}번째 시도"
            try:
                result = await call_next(context)
            except Exception as error:
                span.message = f"{title} → 오류: {error}"
                raise
            # 목록을 돌려주는 도구(list_sources, search_jobs)만 {"result": [...]} 모양이라 개수를 셈
            found = (result.structured_content or {}).get("result")
            if isinstance(found, list):
                span.set_attribute("result_count", len(found))
                title = f"{title} → {len(found)}개"
            span.message = title
            return result

    def _count(self, conversation: str | None, user: str | None, tool: str) -> tuple[int, int]:
        """이 호출의 번호(묶음 안 몇 번째)와 시도 횟수(같은 도구 몇 번째)."""
        group = conversation or format(trace.get_current_span().get_span_context().trace_id, "032x")
        new_question = user in self._new_question
        self._new_question.discard(user)
        # 새 질문이거나 list_sources(대답의 첫 호출)면 번호를 처음부터 다시 셈
        if new_question or tool == "list_sources" or group not in self._calls:
            self._calls.pop(group, None)
            self._calls[group] = Counter()
            if len(self._calls) > MAX_GROUPS:
                self._calls.pop(next(iter(self._calls)))
        calls = self._calls[group]
        calls[tool] += 1
        return calls.total(), calls[tool]


def _log_request(context: MiddlewareContext) -> str | None:
    """도구 호출이 아닌 요청(discover, tools/list)을 부른 사람, 앱, 대화 번호와 함께 남김. 부른 사람을 돌려줌."""
    meta = _meta(context)
    user = _user()
    logfire.info(
        "MCP {method}",
        method=context.method,
        user=user,
        app=_app(meta),
        conversation=meta.get(CONVERSATION_KEY),
        headers=_header_hashes(),
    )
    return user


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


def _header_hashes() -> dict[str, str]:
    """임시: 요청 헤더 이름과 값의 해시 8자리. 질문마다 바뀌는 헤더가 있는지 확인한 뒤 지움.

    값 대신 해시를 남겨 요청끼리 같은 값인지만 비교함. 로그인 토큰과 쿠키는 fastmcp가 빼고 돌려줌.
    서버 안에서 부르는 호출(검색 agent)은 HTTP 요청이 없어 빈 dict.
    """
    return {
        name: sha256(value.encode()).hexdigest()[:8] for name, value in get_http_headers().items()
    }
