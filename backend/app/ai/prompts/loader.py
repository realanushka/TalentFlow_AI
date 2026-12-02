"""Versioned prompt templates: `prompts/<name>/<version>.md`.

The first `---` line splits the file: above it is the system instruction, below it the
user prompt template with `{placeholders}`. The `name/version` string is stored with
every AI result so any output can be traced back to the exact prompt.
"""

from dataclasses import dataclass
from functools import cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Prompt:
    name: str
    version: str
    system: str
    template: str

    @property
    def id(self) -> str:
        return f"{self.name}/{self.version}"

    def render(self, **values: str) -> str:
        text = self.template
        # Plain replacement (not str.format): resume text is full of braces.
        for key, value in values.items():
            text = text.replace("{" + key + "}", value)
        return text


@cache
def load_prompt(name: str, version: str) -> Prompt:
    raw = (PROMPTS_DIR / name / f"{version}.md").read_text(encoding="utf-8")
    system, _, template = raw.partition("\n---\n")
    if not template:
        raise ValueError(f"Prompt {name}/{version} needs a '---' line between system and user")
    return Prompt(name=name, version=version, system=system.strip(), template=template.strip())
