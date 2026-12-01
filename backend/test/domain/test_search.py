import pytest
from pydantic import ValidationError

from domain.profile import Profile
from domain.search import Conditions, JobSearch


def test_job_search_needs_a_job_title():
    """직무명이 없으면 검색하지 않음.

    목적: 프로필 agent가 직무명을 못 뽑았거나 사용자가 다 지운 경우, LLM · 출처 API를 부르기 전에 막음.
    """
    with pytest.raises(ValidationError, match="job title"):
        JobSearch(profile=Profile(), conditions=Conditions())


def test_job_search_accepts_a_profile_with_job_titles():
    search = JobSearch(profile=Profile(job_titles=["Data Analyst"]), conditions=Conditions())

    assert search.profile.job_titles == ["Data Analyst"]
    assert search.conditions.locations == []


@pytest.mark.parametrize(
    "data",
    [
        {"profile": {"job_titles": ["Data Analyst"]}, "conditions": {}, "locations": []},
        {"profile": {"job_titles": ["Data Analyst"]}, "conditions": {"location": ["Berlin"]}},
    ],
)
def test_unknown_key_is_rejected(data):
    with pytest.raises(ValidationError):
        JobSearch.model_validate(data)
