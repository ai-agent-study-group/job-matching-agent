"""JobSearch (검색 agent의 입력: 사용자가 고친 프로필 + 사용자가 고른 조건)."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from domain.profile import NonBlank, Profile

EmploymentType = Literal["full_time", "part_time", "internship", "apprenticeship", "contract"]
WorkMode = Literal["remote", "hybrid", "onsite"]


class Conditions(BaseModel):
    """Conditions the user chose. They cannot be known from a resume."""

    model_config = ConfigDict(extra="forbid")

    locations: list[NonBlank] = Field(
        default_factory=list, description="Cities or regions to work in, e.g. Berlin."
    )
    employment_types: list[EmploymentType] = Field(
        default_factory=list, description="Empty means any employment type."
    )
    work_modes: list[WorkMode] = Field(
        default_factory=list, description="Empty means any work mode."
    )


class JobSearch(BaseModel):
    """The profile as edited by the user, and the conditions the user chose."""

    model_config = ConfigDict(extra="forbid")

    profile: Profile = Field(
        description="The profile returned by /api/profile, as edited by the user. "
        "At least one job title is required."
    )
    conditions: Conditions

    @model_validator(mode="after")
    def needs_job_title(self) -> Self:
        # 직무명 없이 검색하면 LLM · 출처 API만 쓰고 실패함. 프로필 agent는 못 뽑을 수 있어 여기서 검사
        if not self.profile.job_titles:
            raise ValueError("Give at least one job title in profile.job_titles")
        return self
