"""InterviewQuestionSet: job-related questions grouped by competency, plus a neutral
candidate summary. Saved as unapproved drafts that a recruiter edits and approves."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class SuggestedQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Text
    follow_ups: list[Text] = Field(default_factory=list, max_length=3)
    rationale: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = (
        None
    )


class CompetencyGroup(BaseModel):
    model_config = ConfigDict(extra="forbid")

    competency: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    questions: list[SuggestedQuestion] = Field(min_length=1, max_length=4)


class InterviewQuestionSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_summary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1500)]
    competencies: list[CompetencyGroup] = Field(min_length=1, max_length=6)
