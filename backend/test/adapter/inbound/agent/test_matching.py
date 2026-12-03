from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel

from adapter.inbound.agent.matching import (
    RequirementMatch,
    evaluate_requirements,
    match_requirements,
)

PYTHON_TARGET = "Python 데이터 처리 경험"
AIRFLOW_TARGET = "Airflow 파이프라인 운영 경험"
PYTHON_EVIDENCE = "Python으로 데이터 처리 업무를 1년 수행"
AIRFLOW_EVIDENCE = "Airflow로 ETL 파이프라인을 운영했다"
INVALID_EVIDENCE = "Python으로 5년간 일했다"

PROFILE = {
    "experiences": [
        {
            "highlights": [
                {"text": PYTHON_EVIDENCE},
                {"text": AIRFLOW_EVIDENCE},
            ]
        }
    ]
}
PYTHON_REQUIREMENT = {"text": PYTHON_TARGET, "skills": ["Python"]}
AIRFLOW_REQUIREMENT = {"text": AIRFLOW_TARGET, "skills": ["Airflow"]}


def test_match_requirements_keeps_valid_evidence():
    model = TestModel(
        custom_output_args={"verdict": "met", "evidence": PYTHON_EVIDENCE},
    )

    checks = match_requirements(PROFILE, {"requirements": [PYTHON_REQUIREMENT]}, model)

    assert checks == [
        {
            "target": PYTHON_TARGET,
            "kind": "requirement",
            "verdict": "met",
            "evidence": PYTHON_EVIDENCE,
        }
    ]


def test_match_requirements_rejects_invented_evidence():
    model = TestModel(
        custom_output_args={"verdict": "met", "evidence": INVALID_EVIDENCE},
    )

    checks = match_requirements(PROFILE, {"requirements": [PYTHON_REQUIREMENT]}, model)

    assert checks == [
        {
            "target": PYTHON_TARGET,
            "kind": "requirement",
            "verdict": "unknown",
            "evidence": None,
        }
    ]


def test_evaluate_requirements_continues_after_invalid_evidence():
    responses = {
        PYTHON_TARGET: {"verdict": "met", "evidence": INVALID_EVIDENCE},
        AIRFLOW_TARGET: {"verdict": "met", "evidence": AIRFLOW_EVIDENCE},
    }

    def make_agent(target: str) -> Agent[None, RequirementMatch]:
        return Agent(
            TestModel(custom_output_args=responses[target]),
            output_type=RequirementMatch,
        )

    checks = evaluate_requirements(
        PROFILE,
        {
            "requirements": [PYTHON_REQUIREMENT],
            "nice_to_have": [AIRFLOW_REQUIREMENT],
        },
        make_agent,
    )

    assert checks == [
        {
            "target": PYTHON_TARGET,
            "kind": "requirement",
            "verdict": "unknown",
            "evidence": None,
        },
        {
            "target": AIRFLOW_TARGET,
            "kind": "nice_to_have",
            "verdict": "met",
            "evidence": AIRFLOW_EVIDENCE,
        },
    ]
