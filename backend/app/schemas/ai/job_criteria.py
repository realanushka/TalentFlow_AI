"""JobCriteria: skills and experience suggested from a job description.

Only suggestions: the recruiter edits and confirms them before they are saved.
"""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class CriteriaSkill(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    evidence: Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)] | None = None


class JobCriteria(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required_skills: list[CriteriaSkill] = Field(default_factory=list, max_length=30)
    preferred_skills: list[CriteriaSkill] = Field(default_factory=list, max_length=30)
    experience_min: int | None = Field(default=None, ge=0, le=60)
    experience_max: int | None = Field(default=None, ge=0, le=60)
    domain: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None

    @model_validator(mode="after")
    def check_range(self) -> "JobCriteria":
        if (
            self.experience_min is not None
            and self.experience_max is not None
            and self.experience_min > self.experience_max
        ):
            raise ValueError("experience_min can't be greater than experience_max")
        return self
