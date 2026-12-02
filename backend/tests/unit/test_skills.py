"""Step 36: skill normalization and synonyms."""

import pytest

from app.services.matching.skills import clean_skill, normalize_skill


@pytest.mark.parametrize(
    ("raw", "key"),
    [
        ("JS", "javascript"),
        ("  React.JS ", "react"),
        ("ReactJS", "react"),
        ("k8s", "kubernetes"),
        ("Postgres", "postgresql"),
        ("PostgreSQL", "postgresql"),
        ("NodeJS", "node.js"),
        ("Node.js", "node.js"),
        ("Python 3", "python"),
        ("python3", "python3"),  # no space: not treated as a version (keeps "s3", "ec2")
        ("AWS S3", "aws s3"),
        ("EC2", "ec2"),
        ("C++", "c++"),
        ("C#", "c#"),
        (".NET", ".net"),
        ("CI/CD", "ci/cd"),
        ("Restful APIs", "rest api"),
        ("Google Cloud Platform", "gcp"),
        ("scikit learn", "scikit-learn"),
        ("Machine   Learning", "machine learning"),
        ("Go", "go"),
        ("Golang", "go"),
    ],
)
def test_normalize(raw: str, key: str) -> None:
    assert normalize_skill(raw) == key


def test_clean_keeps_spelling() -> None:
    assert clean_skill("  React.JS  ") == "React.JS"


def test_same_key_for_spelling_variants() -> None:
    assert len({normalize_skill(s) for s in ["JS", "javascript", "JavaScript", "ES6"]}) == 1
