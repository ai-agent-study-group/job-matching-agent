"""MCP 도구 호출 기록: 도구 호출마다 Logfire span 하나. 바깥 앱의 호출은 질문별로 묶음.

바깥 앱(claude.ai)이 부를 때: 모든 줄을 이 미들웨어가 엶
┌─ trace 하나 (트리 전체) ────────────────────────
│ Anthropic/ClaudeAI 도구 호출  ← 질문 span
│ ├─ list_sources             ← 묶음 span
│ │  └─ list_sources → 2개    ← 도구 호출 span
│ └─ search_jobs              ← 묶음 span
│    ├─ search_jobs → 3개      ← 도구 호출 span
│    └─ search_jobs → 0개      ← 도구 호출 span
└──────────────────────────────────────────────

JMA 앱이 부를 때: 맨 안쪽 줄만 이 미들웨어가 엶
┌─ trace 하나 (트리 전체) ────────────────────────
│ POST /api/search            ← by FastAPI
│ └─ search run               ← by pydantic-ai
│    └─ running tool          ← by pydantic-ai
│       └─ search_jobs → 3개   ← 도구 호출 span, by on_call_tool
└──────────────────────────────────────────────
"""

from dataclasses import asdict, dataclass
from time import monotonic
from typing import Any, Self

import logfire
from cachetools import TTLCache
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult
from logfire.propagate import ContextCarrier, attach_context
from mcp.types import CallToolRequestParams
from opentelemetry import trace

from adapter.inbound.mcp.caller import Caller

# 같은 묶음에서 도구 호출이 이 시간(초)보다 오래 끊기면 새 질문으로 봄.
QUESTION_GAP = 30


@dataclass
class _SpanNode:
    """Log 내의 span 하나의 값

    도구 호출 줄: on_call_tool이 child 위치로 옮겨 둔 뒤 _call_and_log가 호출마다 엶.
    도구가 끝나면 닫히고, 그 아래에 나중에 붙일 줄이 없어서 _SpanNode로 남기지 않음.
    다음 호출이 child와 같은 도구면 child 아래에 붙음. 다른 도구면 질문 줄 아래에 새 child를 만듦.
    """

    position: ContextCarrier  # 이 span 위치. 예: {"traceparent": "00-01a2…-9936…-01"}
    tool: str | None = None  # 묶음 줄의 도구 이름. 질문 줄은 None
    child: Self | None = None  # 이어 붙일 아래 칸. 질문 줄의 child가 묶음 줄


class ToolCallTracingMiddleware(Middleware):
    """도구 호출을 질문별 trace로 묶어 남기는 미들웨어.

    JMA 앱의 검색 agent는 같은 프로세스에서 불러서, 도구 호출 줄이 agent의 trace 아래에 그대로 붙음.
    바깥 앱은 trace 없이 도구마다 요청을 따로 보내서, 질문 줄 → 도구 묶음 줄 아래에 모음.
    도구가 오류를 내면 span에 그 오류가 같이 남음.
    """

    def __init__(self) -> None:
        # 채팅마다 지금 질문 하나의 위치. 기록 자체는 Logfire에만 있음. 30초 동안 다시 적지 않으면 지워짐.
        # maxsize는 TTLCache가 꼭 받는 인자. 30초 안에 도구를 부른 채팅 수라 닿을 일 없음.
        # timer는 테스트에서 시각을 바꿔 끼울 수 있게 이 모듈의 monotonic을 넘김
        self._questions: TTLCache[str, _SpanNode] = TTLCache(
            maxsize=1000, ttl=QUESTION_GAP, timer=monotonic
        )

    async def on_call_tool(
        self,
        context: MiddlewareContext[CallToolRequestParams],
        call_next: CallNext[CallToolRequestParams, ToolResult],
    ) -> ToolResult:
        caller = Caller.of(context)
        # 이미 열린 span이 있으면(JMA 앱) 그 아래에 그대로 붙음
        if _has_caller_trace():
            return await _call_and_log(context, call_next, caller)

        # 없으면(JMA 앱 아닌 경우) 질문 줄 → 묶음 줄 아래에 붙음. 질문 줄은 채팅 id로 찾음 (없으면 부른 사람 + 앱)
        key = caller.conversation or f"{caller.user} {caller.app}"
        tool = context.message.name
        question = self._questions.get(key)
        if question is None:
            # 처음이거나 30초 넘게 끊김: 질문 줄을 부모 없는 최상위 줄({})로 엶 (새 trace)
            question = _SpanNode(_open_span({}, "{app} 도구 호출", **asdict(caller)))
        if question.child is None or question.child.tool != tool:
            # 질문의 첫 호출이거나 앞 호출과 도구가 다름: 질문 줄 아래에 새 묶음 줄
            question.child = _SpanNode(
                _open_span(question.position, "{tool}", tool=tool), tool=tool
            )
        # 위에서 바꾼 question을 다시 저장. TTLCache는 key가 같으면 새로 갱신됨.
        self._questions[key] = question
        try:
            # 지금 span을 묶음 줄로 바꿈. 이 안에서 여는 도구 호출 줄의 부모가 됨
            with attach_context(question.child.position):
                return await _call_and_log(context, call_next, caller)
        finally:
            # 오류로 끝나도 끝난 때부터 30초를 다시 잼. 예: 출처 30초 대기 초과 뒤 바로 다시 부른 검색
            self._questions[key] = question


async def _call_and_log(
    context: MiddlewareContext[CallToolRequestParams],
    call_next: CallNext[CallToolRequestParams, ToolResult],
    caller: Caller,
) -> ToolResult:
    """
    도구를 실행하고, 도구 호출 span 하나를 열어 caller 정보와 span.message 기록.
    """
    tool = context.message.name
    # span 이름은 대시보드가 찾는 MCP tool call {tool}, 목록에 보이는 제목은 도구 이름 (예: search_jobs)
    with logfire.span(
        "{tool}",
        _span_name="MCP tool call {tool}",
        tool=tool,
        arguments=context.message.arguments,
        **asdict(caller),
    ) as span:
        try:
            # 다음 단계 진행. on_call_tool은 항상 도구 호출 전에 호출되는 함수라서,
            # 다음 단계는 거의 항상 도구 호출
            tool_result = await call_next(context)
        except Exception as error:
            span.message = f"{tool} → 오류: {error}"
            raise
        # tool_result: ToolResult 의 .structured_content에 {"result": [...]} 모양이 들어 있음
        # 해당 span에 메세지를 남기고 result_count 속성에 개수를 남김.
        found = (tool_result.structured_content or {}).get("result")
        if isinstance(found, list):
            span.set_attribute("result_count", len(found))
            span.message = f"{tool} → {len(found)}개"
        return tool_result


def _open_span(parent: ContextCarrier, template: str, **attributes: Any) -> ContextCarrier:
    """parent 위치 아래에 제목 줄 하나를 열자마자 닫고, 나중에 그 아래에 줄을 붙일 수 있게 위치를 돌려줌.

    parent가 {}이면 부모 없는 맨 위 줄 (새 trace).
    """
    # 왼쪽부터 들어감: attach_context로 parent 위치에 옮겨 간 뒤 그 아래에 줄을 엶
    # get_context: 지금 span(방금 연 줄)의 위치의 context를 돌려줌
    with attach_context(parent), logfire.span(template, **attributes):
        return logfire.get_context()


def _has_caller_trace() -> bool:
    """이미 열려 있는 span이 있는지 확인. 있으면 JMA 앱에서 부른 것으로 봄.

    JMA 앱: agent가 도구를 부르면서 running tool span을 먼저 열어 둬서 True.
    바깥 앱 (예: claude.ai): 열려 있는 span이 없어서 False.

    단, 미들웨어보다 먼저 span을 열 수 있는 것이 둘 있음:

        claude.ai가 도구를 부름
        → FastAPI    "HTTP 요청이 왔네" 하고 span을 열 수 있음
        → fastmcp    "MCP 요청이 왔네" 하고 span을 열 수 있음
        → 미들웨어   _has_caller_trace(): 열린 span이 있나?

    하나라도 열면 바깥 앱도 True가 되어 질문별로 묶이지 않음. 그래서 둘 다 observability.py에서 꺼 둠.
    """
    return trace.get_current_span().get_span_context().is_valid
