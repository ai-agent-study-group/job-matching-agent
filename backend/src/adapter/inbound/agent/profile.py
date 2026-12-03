from pydantic_ai import Agent

from domain.profile import Profile

# LLM에게 전달할 시스템 지시문
# 이력서를 Profile 도메인의 모든 필드로 옮기는 규칙
# 근무지 · 고용 형태 · 근무 방식은 사용자가 고르는 값이라 뽑지 않음
INSTRUCTIONS = """
You extract a structured profile from resume text.

Fill every field of the Profile schema from the resume.
Do not invent experience, education, skills or languages that are not in the resume.
Do not output fields that are not in the schema.

Rules:

1. experiences[].highlights: copy each line that says what the candidate did,
   exactly as written, one line per highlight.
   Do not shorten, rephrase, translate or split a line.
2. A line that only lists technologies (e.g. "Tech stack: Python, SQL") is also
   one highlight of that role.
3. Skill lists outside any role (e.g. a Skills section) go to other_skills.
4. highlights[].skills: the tools and technologies named in that line,
   in their official name (Postgres -> PostgreSQL). Do not change the text itself.
5. languages[].level: turn the stated level into basic, good, fluent or native.
6. job_titles: suggest job titles to search for, based on the roles and skills
   in the resume. Use titles common in job postings, in English,
   and also in German when relevant to jobs in Germany.
   Do not extract preferred locations, employment type or work mode.
   The user chooses those.
7. Dates are "YYYY-MM", or "YYYY" when only the year is written.
   Set end to null only when the role is ongoing.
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
        output_type=Profile,
        instructions=INSTRUCTIONS,
    )
