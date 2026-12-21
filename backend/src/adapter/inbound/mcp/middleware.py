"""MCP 도구 호출 기록: 도구 호출마다 Logfire span 하나. 바깥 앱의 호출은 질문별로 묶음."""

from dataclasses import asdict, dataclass
from time import monotonic
from typing import Any, Self

import logfire
from cachetools import TTLCache
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult
from logfire.propagate import ContextCarrier, attach_context
from opentelemetry import trace

from adapter.inbound.mcp.caller import Caller

# 같은 묶음에서 도구 호출이 이 시간(초)보다 오래 끊기면 새 질문으로 봄.
QUESTION_GAP = 30


@dataclass
class _Row:
    """위치만 남겨 둔 Logfire 줄 하나. 나중에 그 아래에 줄을 이어 붙이는 용.

    바깥 앱의 질문 하나는 질문 줄 _Row 하나이고, 그 child가 묶음 줄 _Row:

        Anthropic/ClaudeAI 도구 호출     ← 질문 줄 _Row(position)
        ├─ list_sources                  ← 묶음 줄 (지나간 것은 남기지 않음)
        │  └─ list_sources → 2개         ← 도구 호출 줄
        └─ search_jobs                   ← 묶음 줄 = 질문 줄의 child, _Row(position, tool)
           ├─ search_jobs → 3개          ← 도구 호출 줄
           └─ search_jobs → 0개          ← 도구 호출 줄

    도구 호출 줄: on_call_tool이 child 위치로 옮겨 둔 뒤 _call_and_log가 호출마다 엶.
    도구가 끝나면 닫히고, 그 아래에 나중에 붙일 줄이 없어서 _Row로 남기지 않음.
    다음 호출이 child와 같은 도구면 child 아래에 붙음. 다른 도구면 질문 줄 아래에 새 child를 만듦.
    """

    position: ContextCarrier  # 이 줄 위치. 예: {"traceparent": "00-01a2…-9936…-01"}
    tool: str | None = None  # 묶음 줄의 도구 이름. 질문 줄은 None
    child: Self | None = None  # 이어 붙일 아래 줄. 질문 줄의 child가 묶음 줄


class ToolCallLogging(Middleware):
    """도구 이름, 넘긴 값, 부른 사람, 앱, 채팅 id, 결과 수를 남기는 미들웨어.

    JMA 앱의 검색 agent는 자기 trace를 _meta에 실어 보내서, 도구 호출 줄이 그 trace 아래에 붙음.
    바깥 앱은 trace 없이 도구마다 요청을 따로 보내서, 질문 줄 → 도구 묶음 줄 아래에 모음.
    도구가 오류를 내면 span에 그 오류가 같이 남음.
    """

    def __init__(self) -> None:
        # 묶음 기준별 질문. 30초 동안 다시 적지 않으면 지워짐.
        # maxsize는 TTLCache가 꼭 받는 인자. 30초 안에 도구를 부른 채팅 수라 닿을 일 없음.
        # timer는 테스트에서 시각을 바꿔 끼울 수 있게 이 모듈의 monotonic을 넘김
        self._questions: TTLCache[str, _Row] = TTLCache(
            maxsize=1000, ttl=QUESTION_GAP, timer=monotonic
        )

    async def on_call_tool(self, context: MiddlewareContext, call_next: CallNext) -> ToolResult:
        caller = Caller.of(context)
        # 부른 쪽이 넘겨 준 trace가 있으면(JMA 앱) 그 아래에 그대로 붙음
        if _has_caller_trace():
            return await _call_and_log(context, call_next, caller)

        # 없으면(바깥 앱) 질문 줄 → 도구 묶음 줄 아래에 붙음. 묶음 기준은 채팅 id, 없으면 부른 사람 + 앱
        key = caller.conversation or f"{caller.user} {caller.app}"
        tool = context.message.name
        question = self._questions.get(key)
        if question is None:
            # 처음이거나 30초 넘게 끊김: 질문 줄을 부모 없는 맨 위 줄({})로 엶 (새 trace)
            question = _Row(_open_row({}, "{app} 도구 호출", **asdict(caller)))
        if question.child is None or question.child.tool != tool:
            # 질문의 첫 호출이거나 앞 호출과 도구가 다름: 질문 줄 아래에 새 묶음 줄
            question.child = _Row(_open_row(question.position, "{tool}", tool=tool), tool=tool)
        # 동시에 들어온 호출(예: get_job 여러 개)도 같은 질문을 보게 바로 적음
        self._questions[key] = question
        try:
            with attach_context(question.child.position):
                return await _call_and_log(context, call_next, caller)
        finally:
            # 오류로 끝나도 끝난 때부터 30초를 다시 잼. 예: 출처 30초 대기 초과 뒤 바로 다시 부른 검색
            self._questions[key] = question


async def _call_and_log(
    context: MiddlewareContext, call_next: CallNext, caller: Caller
) -> ToolResult:
    """도구를 부르고, 부른 쪽이 옮겨 둔 위치 아래에 도구 호출 줄 하나를 남김. 줄 제목에 결과 수나 오류를 보임."""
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


def _open_row(parent: ContextCarrier, template: str, **attributes: Any) -> ContextCarrier:
    """parent 위치 아래에 제목 줄 하나를 열자마자 닫고, 나중에 그 아래에 줄을 붙일 수 있게 위치를 돌려줌.

    parent가 {}이면 부모 없는 맨 위 줄 (새 trace).
    """
    # 왼쪽부터 들어감: attach_context로 parent 위치에 옮겨 간 뒤 그 아래에 줄을 엶
    with attach_context(parent), logfire.span(template, **attributes):
        return logfire.get_context()


def _has_caller_trace() -> bool:
    """부른 쪽이 trace를 넘겨 줬는지. fastmcp가 _meta의 traceparent를 지금 trace로 삼아 둠."""
    return trace.get_current_span().get_span_context().is_valid
