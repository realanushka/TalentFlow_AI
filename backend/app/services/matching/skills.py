"""Skill normalization: one comparison key per skill, however it is spelled.

    "  React.JS " -> "react"      "k8s" -> "kubernetes"      "Postgres" -> "postgresql"

`clean_skill` is the display form (what the user typed, tidied). `normalize_skill` is the
key used for matching and de-duplication. Changing the synonym map changes match results,
so it is versioned together with the scoring config (SKILLS_VERSION).
"""

import re

SKILLS_VERSION = "skills-v1"

_SPACES = re.compile(r"\s+")
# Keep characters that carry meaning in skill names: c++, c#, .net, node.js, ci/cd.
_STRIP = re.compile(r"[^\w+#./ -]")
# "python 3", "java 17", "vue v3". Needs a space, so "s3", "ec2" and "web3" stay intact.
_TRAILING_VERSION = re.compile(r"(?<=[a-z])\s+v?\d+(\.\d+)*$")

SYNONYMS: dict[str, str] = {
    # languages
    "js": "javascript",
    "ecmascript": "javascript",
    "es6": "javascript",
    "ts": "typescript",
    "py": "python",
    "golang": "go",
    "c sharp": "c#",
    "csharp": "c#",
    "cpp": "c++",
    "objective c": "objective-c",
    # frontend
    "react.js": "react",
    "reactjs": "react",
    "react js": "react",
    "vue.js": "vue",
    "vuejs": "vue",
    "angularjs": "angular",
    "angular.js": "angular",
    "next.js": "nextjs",
    "next": "nextjs",
    "html5": "html",
    "css3": "css",
    "tailwindcss": "tailwind",
    "tailwind css": "tailwind",
    # backend
    "node": "node.js",
    "nodejs": "node.js",
    "node js": "node.js",
    "express.js": "express",
    "expressjs": "express",
    "dotnet": ".net",
    "asp.net core": "asp.net",
    "spring boot": "spring",
    "springboot": "spring",
    "fast api": "fastapi",
    "ror": "ruby on rails",
    "rails": "ruby on rails",
    # data
    "postgres": "postgresql",
    "psql": "postgresql",
    "pg": "postgresql",
    "mongo": "mongodb",
    "ms sql": "sql server",
    "mssql": "sql server",
    "microsoft sql server": "sql server",
    "elastic search": "elasticsearch",
    "es": "elasticsearch",
    "redis cache": "redis",
    "ml": "machine learning",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "llms": "llm",
    "large language models": "llm",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "tf": "tensorflow",
    "pyspark": "spark",
    "apache spark": "spark",
    "apache kafka": "kafka",
    # cloud / ops
    "k8s": "kubernetes",
    "kube": "kubernetes",
    "amazon web services": "aws",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "microsoft azure": "azure",
    "ci/cd": "ci/cd",
    "cicd": "ci/cd",
    "ci cd": "ci/cd",
    "continuous integration": "ci/cd",
    "github action": "github actions",
    "terraform cloud": "terraform",
    "docker compose": "docker",
    "docker-compose": "docker",
    "rest": "rest api",
    "restful": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "rest apis": "rest api",
    "graph ql": "graphql",
    # practices
    "tdd": "test-driven development",
    "test driven development": "test-driven development",
    "oop": "object-oriented programming",
    "object oriented programming": "object-oriented programming",
    "agile/scrum": "scrum",
}


def clean_skill(skill: str) -> str:
    """Display form: trimmed, single spaces."""
    return _SPACES.sub(" ", skill).strip()


def normalize_skill(skill: str) -> str:
    """Comparison key: lowercase, tidy punctuation, strip versions, apply synonyms."""
    key = _STRIP.sub(" ", clean_skill(skill).lower())
    key = _SPACES.sub(" ", key).strip(" -/").rstrip(".")  # keep the dot in ".net"
    if key in SYNONYMS:
        return SYNONYMS[key]
    unversioned = _TRAILING_VERSION.sub("", key).strip()
    if unversioned and unversioned != key:
        key = unversioned
    return SYNONYMS.get(key, key)
