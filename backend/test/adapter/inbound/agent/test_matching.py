import asyncio

from pydantic_ai.models.test import TestModel

from adapter.inbound.agent.dto import RequirementMatch
from adapter.inbound.agent.matching import create_matching_agent


def test_matching_agent_returns_requirement_match():
    evidence = "Built reports with SQL"
    model = TestModel(
        custom_output_args={
            "verdict": "met",
            "evidence": evidence,
        }
    )
    agent = create_matching_agent(model)

    result = asyncio.run(
        agent.run(
            f"Requirement: Experience building reports with SQL.\nCandidate profile: {evidence}"
        )
    )

    assert isinstance(result.output, RequirementMatch)
    assert result.output.verdict == "met"
    assert result.output.evidence == evidence


def test_matching_agent_is_named():
    # Logfire에서 agent별로 나눠 보는 이름 ("matching run")
    assert create_matching_agent("test").name == "matching"
