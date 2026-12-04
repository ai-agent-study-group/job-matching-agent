import os

import logfire

from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.models.test import TestModel

logfire.configure(
    service_name="local-mcp-agent",
    environment="local",
)

logfire.instrument_pydantic_ai()
logfire.instrument_mcp()

toolset = MCPToolset(
    "http://127.0.0.1:8001/mcp"
)

agent = Agent(
    TestModel(),
    name="mcp-job-agent",
    toolsets=[toolset],
    system_prompt="You are a job search assistant.",
)


def run_agent():
    status = "success"

    with logfire.span("agent.workflow") as span:
        try:
            result = agent.run_sync(
                "Find available engineering jobs."
            )

            print(result.output)

        except Exception as exc:
            status = "error"

            logfire.error(
                "Agent execution failed",
                error=str(exc),
            )

            raise

        finally:
            span.set_attribute("workflow_status", status)


if __name__ == "__main__":
    runs = int(os.getenv("AGENT_RUNS", "1"))

    try:
        for i in range(runs):
            print(f"Agent run {i + 1}/{runs}")

            try:
                run_agent()
            except Exception:
                pass

    finally:
        logfire.force_flush()