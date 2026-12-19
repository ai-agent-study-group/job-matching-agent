from types import SimpleNamespace

from fastmcp import FastMCP
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.messages import ModelResponse, ToolReturnPart

from adapter.inbound.agent.search import create_search_agent, extract_jobs


def test_extract_jobs():
    postings = [
        {
            "source": "arbeitsagentur",
            "id": "123",
            "company": "Example GmbH",
            "title": "Data Analyst",
            "location": "Berlin",
        }
    ]

    result = SimpleNamespace(
        all_messages=lambda: [
            ModelResponse(
                parts=[
                    ToolReturnPart(
                        tool_name="search_jobs",
                        content=postings,
                        tool_call_id="test-123",
                    )
                ]
            )
        ]
    )

    jobs = extract_jobs(result)

    assert len(jobs) == 1
    assert jobs[0].title == "Data Analyst"
    assert jobs[0].source == "arbeitsagentur"


def test_search_agent_is_named():
    # Logfire에서 agent별로 나눠 보는 이름 ("search run")
    agent = create_search_agent("test", MCPToolset(FastMCP("jobs")))
    assert agent.name == "search"
