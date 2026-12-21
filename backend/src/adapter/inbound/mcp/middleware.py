"""MCP 도구 호출 기록: 도구 호출마다 Logfire span 하나. 바깥 앱의 호출은 질문별로 묶음."""

from collections.abc import Generator
from contextlib import contextmanager, nullcontext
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
class _Question:
    """질문 줄 하나와, 그 아래에서 마지막으로 연 도구 묶음 줄."""

    row: ContextCarrier
    tool: str | None = None
    group: ContextCarrier | None = None

    @classmethod
    def start(cls, caller: Caller) -> Self:
        """질문 줄을 요청 아래가 아니라 맨 위 줄로 새로 엶."""
        with attach_context({}):  # attach_context(제너레이터 함수): 적어둔 위치로 이동
            # {}: 빈 dict, 부모가 없는 맨 위 줄로 이동 (새 묶음(trace) 시작)
            return cls(_row("{app} 도구 호출", **asdict(caller)))

    def group_for(self, tool: str) -> ContextCarrier:
        """이 도구의 묶음 줄. 앞 호출과 도구가 다르면 새로 엶."""
        if tool != self.tool:
            # self.row: {"traceparent": "00-01a2…-9936…-01"}, 질문 줄 제일 아래 줄 (같은 trace에 묶임)
            with attach_context(self.row):
                self.group = _row("{tool}", tool=tool)
            self.tool = tool
        return self.group


class QuestionRows:
    """바깥 앱의 질문 줄과 도구 묶음 줄. 요청이 따로 와도 같은 질문의 호출을 한 줄 아래에 모음.

    바깥 앱은 도구 호출마다 요청을 따로 보내서, 다음 호출을 어느 줄 아래에 붙일지 적어 둠.
    """

    def __init__(self) -> None:
        # 묶음 기준(Caller.key)별 지금 질문. 30초 동안 다시 적지 않으면 지워짐.
        # maxsize는 TTLCache가 꼭 받는 인자. 30초 안에 도구를 부른 채팅 수라 닿을 일 없음.
        # timer는 테스트에서 시각을 바꿔 끼울 수 있게 이 모듈의 monotonic을 넘김
        self._questions: TTLCache[str, _Question] = TTLCache(
            maxsize=1000, ttl=QUESTION_GAP, timer=monotonic
        )

    @contextmanager
    def under(self, caller: Caller, tool: str) -> Generator[None]:
        """이 호출을 지금 질문의 도구 묶음 줄 아래에 붙임."""
        question = self._questions.get(caller.key) or _Question.start(caller)
        # 동시에 들어온 호출(예: get_job 여러 개)도 같은 질문을 보게 바로 적음
        self._questions[caller.key] = question
        with attach_context(question.group_for(tool)):
            try:
                yield
            finally:
                # 끝난 때부터 30초를 다시 잼. 출처가 늦게 응답한 호출을 다시 불러도 같은 질문
                self._questions[caller.key] = question


class ToolCallLogging(Middleware):
    """도구 이름, 넘긴 값, 부른 사람, 앱, 채팅 id, 결과 수를 남기는 미들웨어.

    JMA 앱의 검색 agent는 자기 trace를 _meta에 실어 보내서, 도구 호출 줄이 그 trace 아래에 붙음.
    바깥 앱은 trace 없이 도구마다 요청을 따로 보내서, 질문 줄 아래에 모음.
    도구가 오류를 내면 span에 그 오류가 같이 남음.
    """

    def __init__(self) -> None:
        self._questions = QuestionRows()

    async def on_call_tool(self, context: MiddlewareContext, call_next: CallNext) -> ToolResult:
        tool = context.message.name
        caller = Caller.of(context)
        # 부른 쪽이 넘겨 준 trace가 있으면(JMA 앱) 그 아래에 그대로 붙음. 없으면(바깥 앱) 질문 줄 아래
        parent = nullcontext() if _has_caller_trace() else self._questions.under(caller, tool)
        # 줄을 준비만 함. 실제로 여는 건 아래 with에 들어갈 때라, parent가 옮긴 위치 아래에 열림
        row = logfire.span(
            "MCP tool call {tool}",
            tool=tool,
            arguments=context.message.arguments,
            **asdict(caller),
        )
        with parent, row as span:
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


def _row(template: str, **attributes: Any) -> ContextCarrier:
    """제목 줄 하나를 남기고, 나중에 그 아래에 줄을 붙일 수 있게 위치를 돌려줌."""
    with logfire.span(template, **attributes):
        return logfire.get_context()


def _has_caller_trace() -> bool:
    """부른 쪽이 trace를 넘겨 줬는지. fastmcp가 _meta의 traceparent를 지금 trace로 삼아 둠."""
    return trace.get_current_span().get_span_context().is_valid
