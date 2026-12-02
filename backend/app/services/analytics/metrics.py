"""Metric definitions. Each metric says what it counts, so the UI can show it in a tooltip.

Rates and averages need at least MIN_SAMPLE_SIZE data points; below that the value is
withheld and shown as "not enough data", because a rate from 2 candidates means nothing.
"""

from dataclasses import dataclass

MIN_SAMPLE_SIZE = 5


@dataclass(frozen=True)
class MetricDef:
    key: str
    label: str
    unit: str  # "count" | "percent" | "days"
    definition: str
    needs_sample: bool  # rates/averages: guarded by MIN_SAMPLE_SIZE


OPEN_JOBS = MetricDef(
    "open_jobs",
    "Open jobs",
    "count",
    "Jobs with status Open that are not archived.",
    False,
)
APPLICANTS = MetricDef(
    "applicants",
    "Applicants in pipeline",
    "count",
    "All applications to jobs that are not archived, in any stage "
    "(including rejected and withdrawn).",
    False,
)
ACTIVE = MetricDef(
    "active_applicants",
    "Active applicants",
    "count",
    "Applications not yet hired, rejected or withdrawn.",
    False,
)
HIRES = MetricDef(
    "hires",
    "Hires",
    "count",
    "Applications in the Hired stage.",
    False,
)
INTERVIEW_TO_OFFER = MetricDef(
    "interview_to_offer",
    "Interview → offer",
    "percent",
    "Of the applications that ever reached Interview, the share that later reached Offer or "
    "Hired. Sample size = applications that reached Interview.",
    True,
)
AVG_TIME_TO_HIRE = MetricDef(
    "avg_days_to_hire",
    "Average time to hire",
    "days",
    "Average days from an application's creation to it entering Hired. Sample size = hires.",
    True,
)
TIME_IN_STAGE = (
    "Average days applications spent in each stage before moving on. Only finished stays "
    "count (time in the current stage is not included). Sample size = finished stays."
)
