from typing import Literal

from pydantic import BaseModel


class RequirementMatch(BaseModel):
    verdict: Literal["met", "partial", "unmet", "unknown"]
    evidence: str | None
