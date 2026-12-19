"""MCP 도구 호출 기록: 도구 호출마다 Logfire span 하나."""

import logfire
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult


class ToolCallLogging(Middleware):
    """도구 이름, 넘긴 값, 부른 사람, 앱, 결과 수를 남기는 미들웨어.

    claude.ai 같은 외부 앱의 호출과 검색 agent가 서버 안에서 부르는 호출이 모두 지나감.
    도구가 오류를 내면 span에 그 오류가 같이 남음.
    """

    async def on_call_tool(self, context: MiddlewareContext, call_next: CallNext) -> ToolResult:
        # 부른 사람은 로그인 토큰의 sub. 검색 agent처럼 서버 안에서 부르면 토큰이 없어 None
        token = get_access_token()
        with logfire.span(
            "MCP tool call {tool}",
            tool=context.message.name,
            arguments=context.message.arguments,
            user=token.claims.get("sub") if token else None,
            # 앱은 토큰의 client_id (claude.ai 등). fastmcp 기록을 꺼서 여기서 남김
            app=token.client_id if token else None,
        ) as span:
            result = await call_next(context)
            # 목록을 돌려주는 도구(list_sources, search_jobs)만 {"result": [...]} 모양이라 개수를 셈
            found = (result.structured_content or {}).get("result")
            if isinstance(found, list):
                span.set_attribute("result_count", len(found))
            return result
