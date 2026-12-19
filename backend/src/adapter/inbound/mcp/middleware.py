"""MCP 도구 호출 기록: 도구 호출마다 Logfire span 하나."""

from collections import Counter

import logfire
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult
from opentelemetry import trace

# 호출 번호를 세는 묶음을 최근 1000개까지만 기억. 넘으면 가장 오래된 묶음부터 지움
MAX_GROUPS = 1000


class ToolCallLogging(Middleware):
    """도구 이름, 넘긴 값, 부른 사람, 앱, 대화 번호, 결과 수, 호출 번호, 시도 횟수를 남기는 미들웨어.

    claude.ai 같은 외부 앱의 호출과 검색 agent가 서버 안에서 부르는 호출이 모두 지나감.
    도구가 오류를 내면 span에 그 오류가 같이 남음.
    """

    def __init__(self) -> None:
        # 묶음마다 도구별 호출 수. 묶음은 claude.ai 대화 번호, 없으면 요청 하나(trace)
        self._calls: dict[str, Counter[str]] = {}

    async def on_call_tool(self, context: MiddlewareContext, call_next: CallNext) -> ToolResult:
        tool = context.message.name
        meta = context.fastmcp_context.request_context.meta or {}
        # claude.ai가 _meta에 넣어 보내는 대화 번호 (Anthropic 전용 항목)
        conversation = meta.get("com.anthropic/session")
        number, attempt = self._count(conversation, tool)
        # 부른 사람은 로그인 토큰의 sub. 검색 agent처럼 서버 안에서 부르면 토큰이 없어 None
        token = get_access_token()
        with logfire.span(
            "MCP tool call {tool}",
            tool=tool,
            arguments=context.message.arguments,
            user=token.claims.get("sub") if token else None,
            # 앱은 _meta의 앱 이름 (예: Anthropic/ClaudeAI)
            app=(meta.get("io.modelcontextprotocol/clientInfo") or {}).get("name"),
            # 이름에 session이 들어가면 Logfire가 값을 가려서 conversation으로 남김
            conversation=conversation,
            number=number,
            attempt=attempt,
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

    def _count(self, conversation: str | None, tool: str) -> tuple[int, int]:
        """이 호출의 번호(묶음 안 몇 번째)와 시도 횟수(같은 도구 몇 번째)."""
        group = conversation or format(trace.get_current_span().get_span_context().trace_id, "032x")
        # list_sources는 대답의 첫 호출이라 번호를 처음부터 다시 셈
        if tool == "list_sources" or group not in self._calls:
            self._calls.pop(group, None)
            self._calls[group] = Counter()
            if len(self._calls) > MAX_GROUPS:
                self._calls.pop(next(iter(self._calls)))
        calls = self._calls[group]
        calls[tool] += 1
        return calls.total(), calls[tool]
