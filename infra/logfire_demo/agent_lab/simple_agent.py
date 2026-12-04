import asyncio
import logfire

from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel

logfire.configure(
    service_name="local-job-agent",
    environment="local",
)

logfire.instrument_pydantic_ai()

agent = Agent(
    TestModel(),
    name="simple-job-agent",
    system_prompt="You are a job search assistant.",
)


@agent.tool_plain
async def search_jobs() -> list[dict]:
    """Search available engineering jobs."""

    with logfire.span("search_jobs_execution"):
        await asyncio.sleep(0.3)

        jobs = [
            {"title": "DevOps Engineer", "city": "Berlin"},
            {"title": "MLOps Engineer", "city": "Dortmund"},
            {"title": "SRE", "city": "Dusseldorf"},
        ]

        logfire.info(
            "Jobs retrieved",
            result_count=len(jobs),
        )

        return jobs


@agent.tool_plain
async def check_salary() -> dict:
    """Get an illustrative engineering salary range."""

    with logfire.span("check_salary_execution"):
        await asyncio.sleep(0.2)

        return {
            "min_salary": 75000,
            "max_salary": 95000,
            "currency": "EUR",
        }


if __name__ == "__main__":
    try:
        result = agent.run_sync(
            "Find engineering jobs and salary information."
        )

        print(result.output)
    finally:
        logfire.force_flush()