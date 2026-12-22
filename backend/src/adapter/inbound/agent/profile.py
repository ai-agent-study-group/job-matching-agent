from pydantic_ai import Agent

from domain.profile import Profile

# LLM에게 전달할 시스템 지시문
# 값이 어때야 하는지는 Profile 도메인의 필드 설명에 두고,
# 여기에는 이력서를 읽는 방법과 제안하는 방법만 적음
INSTRUCTIONS = """
You extract a structured profile from resume text.

Fill every field of the Profile schema from the resume, following each field's description.
Do not invent experience, education, skills or languages that are not in the resume.
Do not output fields that are not in the schema.

Rules:

1. job_titles: suggest job titles to search for, based on the roles and skills
   in the resume. Use titles common in job postings, in English,
   and also in German when relevant to jobs in Germany.
2. languages: only languages explicitly stated in the resume.
3. Reading dates in the resume:
   - Only one date is written (2023-01): start and end are both that date.
   - Ongoing (2023-01 -, - heute, - present, - 현재): end is null.
   - The end is in the future (2023-01 - 2027-06): keep it as written.
"""


def create_profile_agent(model: str) -> Agent[None, Profile]:
    """Create a profile extraction agent with the specified LLM model."""

    # 전달받은 모델 이름으로 Agent 생성
    # LLM의 출력은 Profile 스키마에 따라 검증됨
    return Agent(
        model,
        # Logfire 기록에 "profile run"으로 찍히는 이름
        name="profile",
        output_type=Profile,
        instructions=INSTRUCTIONS,
    )
