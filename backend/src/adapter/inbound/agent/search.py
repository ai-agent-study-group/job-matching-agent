"""Search agent: find job postings using MCP tools."""

import json

from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.messages import ToolReturnPart

from domain.job import JobPosting
from domain.search import JobSearch

SEARCH_PROMPT = """
You are a job search agent.
The user message is a job search in JSON.
job_titles, languages and experiences come from the candidate's resume,
edited by the user. conditions were chosen by the user.
Your job is to find postings that match it.
The postings are collected from your search_jobs results,
and their full text is read in a later step.

1. Call list_sources and pick the source that fits the search.
2. Call get_usage(source) and build params from that schema
   using the search.
   Follow each field's description, e.g. the language of place names.
3. Call search_jobs(source, params) once.
   If it returns an error, fix params as the error says
   and call it again.
4. After the search, reply with one short line.
   Do not list the postings.
"""


def create_search_agent(
    model: str,
    mcp_toolset: MCPToolset,
) -> Agent:
    """Create a search agent connected to MCP tools."""
    return Agent(
        model,
        # Logfire 기록에 "search run"으로 찍히는 이름
        name="search",
        toolsets=[mcp_toolset.filtered(lambda ctx, tool: tool.name != "get_job")],
        instructions=SEARCH_PROMPT,
        output_type=str,
        retries={"tools": 5},
    )


def search_message(search: JobSearch) -> str:
    """The user message for the search agent: only the values the search uses."""
    # 학력 · 기술 · 경력 문장은 검색에 쓰지 않아 뺌. 경력은 직책과 기간만 (경력 수준 판단용, #80)
    profile = search.profile.model_dump(
        include={
            "job_titles": True,
            "languages": True,
            "experiences": {"__all__": {"title", "start", "end"}},
        }
    )
    return json.dumps({**profile, "conditions": search.conditions.model_dump()}, ensure_ascii=False)


def extract_jobs(result) -> list[JobPosting]:
    """Extract unique job postings from search_jobs tool responses."""
    jobs: dict[tuple[str, str], JobPosting] = {}

    for message in result.all_messages():
        for part in message.parts:
            if not isinstance(part, ToolReturnPart):
                continue

            if part.tool_name != "search_jobs":
                continue

            if not isinstance(part.content, list):
                continue

            for item in part.content:
                job = JobPosting.model_validate(item)
                key = (job.source, job.id)

                jobs.setdefault(key, job)

    return list(jobs.values())
