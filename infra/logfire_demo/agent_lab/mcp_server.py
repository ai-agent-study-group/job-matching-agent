import asyncio
import os

import logfire
from mcp.server.fastmcp import FastMCP

logfire.configure(
    service_name="local-mcp-server",
    environment="local",
)

logfire.instrument_mcp()

mcp = FastMCP(
    "Job Search MCP",
    host="127.0.0.1",
    port=8001,
    stateless_http=True,
    json_response=True,
)

MODE = os.getenv("MCP_MODE", "normal")


@mcp.tool()
async def search_jobs() -> list[dict]:
    """Search available engineering jobs."""

    with logfire.span("mcp.search_jobs"):

        delay = 2.0 if MODE == "slow" else 0.3

        await asyncio.sleep(delay)

        if MODE == "error":
            logfire.error("Job database unavailable")
            raise RuntimeError("Database unavailable")

        jobs = [
            {"id": 1, "title": "DevOps Engineer"},
            {"id": 2, "title": "MLOps Engineer"},
            {"id": 3, "title": "Platform Engineer"},
        ]

        logfire.info(
            "MCP job search completed",
            result_count=len(jobs),
            latency_ms=delay * 1000,
        )

        return jobs


@mcp.tool()
async def get_job_details() -> dict:
    """Retrieve details of an engineering job."""

    with logfire.span("mcp.get_job_details"):

        await asyncio.sleep(0.2)

        return {
            "id": 1,
            "title": "DevOps Engineer",
            "skills": ["AWS", "Kubernetes", "Terraform"],
            "location": "Germany",
        }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")