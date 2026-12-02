"""Resume text → validated ParsedResume (LLM call, validation, one retry, else failure)."""

from datetime import date

from app.ai.llm.base import LLMClient
from app.ai.llm.structured import structured_call
from app.ai.prompts.loader import load_prompt
from app.schemas.ai.parsed_resume import ParsedResume

# v2: tells the model today's date (v1 counted "Present" as ~2024 and was ~2 years low).
PROMPT_NAME, PROMPT_VERSION = "resume_parse", "v2"
# Keep requests bounded (cost + context); resumes are capped at MAX_PDF_PAGES anyway.
MAX_RESUME_CHARS = 30_000


def resume_prompt_id() -> str:
    return load_prompt(PROMPT_NAME, PROMPT_VERSION).id


async def parse_resume(llm: LLMClient, resume_text: str) -> ParsedResume:
    prompt = load_prompt(PROMPT_NAME, PROMPT_VERSION)
    return await structured_call(
        llm,
        # The model has no clock: give it today so "Present" is counted correctly.
        system=prompt.system.replace("{today}", date.today().isoformat()),
        prompt=prompt.render(resume_text=resume_text[:MAX_RESUME_CHARS]),
        schema=ParsedResume,
    )
