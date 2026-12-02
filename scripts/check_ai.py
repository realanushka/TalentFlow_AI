"""Check the AI provider setup in backend/.env (Step 31): one real call of each kind.

    python scripts/check_ai.py             # check settings, list models, test LLM + embeddings
    python scripts/check_ai.py --models    # only list the models your key can use

Uses a tiny synthetic resume. Prints no secrets (the key is shown masked).
Run from the project root with the venv active.
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ai.embeddings.factory import get_embeddings  # noqa: E402
from app.ai.extraction.evidence import verify_evidence  # noqa: E402
from app.ai.extraction.parse_resume import parse_resume  # noqa: E402
from app.ai.llm.base import LLMError, LLMNotConfigured, LLMOutputInvalid  # noqa: E402
from app.ai.llm.factory import get_llm  # noqa: E402
from app.core.config import settings  # noqa: E402

SAMPLE = """Robin Example
Backend Engineer - robin.example@example.com
Skills: Python, PostgreSQL, Docker
Experience: Software Engineer at Example Corp (2020 - 2025)
"""


def masked(value: str | None) -> str:
    if not value:
        return "(empty)"
    return f"set, {len(value)} chars, ends ...{value[-4:]}" if len(value) > 8 else "set (short!)"


def list_models() -> None:
    from google import genai

    if not settings.LLM_API_KEY:
        print("LLM_API_KEY is empty: can't list models.")
        return
    client = genai.Client(api_key=settings.LLM_API_KEY)
    gen, emb = [], []
    for m in client.models.list():
        name = (m.name or "").removeprefix("models/")
        actions = m.supported_actions or []
        if "generateContent" in actions:
            gen.append(name)
        if "embedContent" in actions:
            emb.append(name)
    print("Models for LLM_MODEL (text generation):")
    for n in sorted(gen):
        print(f"  {n}")
    print("Models for EMBEDDING_MODEL:")
    for n in sorted(emb):
        print(f"  {n}")


async def check() -> int:
    print("Settings (backend/.env):")
    print(f"  LLM_PROVIDER       {settings.LLM_PROVIDER or '(empty)'}")
    print(f"  LLM_MODEL          {settings.LLM_MODEL or '(empty)'}")
    print(f"  LLM_API_KEY        {masked(settings.LLM_API_KEY)}")
    print(f"  EMBEDDING_PROVIDER {settings.EMBEDDING_PROVIDER or '(empty)'}")
    print(f"  EMBEDDING_MODEL    {settings.EMBEDDING_MODEL or '(empty)'}")
    print(f"  EMBEDDING_API_KEY  {masked(settings.EMBEDDING_API_KEY)}")
    failures = 0

    print("\n1) Structured resume extraction")
    try:
        llm = get_llm()
        start = time.perf_counter()
        parsed = await parse_resume(llm, SAMPLE)
        profile, flagged = verify_evidence(parsed, SAMPLE)
        print(f"  OK in {time.perf_counter() - start:.1f}s with {llm.model_version}")
        print(f"  name={parsed.full_name.value!r} email={parsed.email.value!r}")
        print(
            f"  skills={[s.name for s in parsed.skills]}"
            f" years={parsed.total_experience_years.value}"
        )
        print(f"  values without verifiable evidence: {flagged}")
    except LLMNotConfigured as exc:
        failures += 1
        print(f"  NOT CONFIGURED: {exc}")
    except LLMOutputInvalid:
        failures += 1
        print("  The model answered, but twice with JSON that doesn't match the schema.")
    except LLMError as exc:
        failures += 1
        hint = (
            " (check the key and model name)" if not exc.retryable else " (try again in a minute)"
        )
        print(f"  PROVIDER ERROR: {exc}{hint}")

    print("\n2) Embeddings")
    client = get_embeddings()
    if client is None:
        print("  Off (EMBEDDING_PROVIDER/MODEL/KEY not set). Matching works without it.")
    else:
        try:
            vectors = await client.embed(["Python backend engineer", "PostgreSQL and Docker"])
            ok = all(len(v) == settings.EMBEDDING_DIMENSIONS for v in vectors)
            print(
                f"  {'OK' if ok else 'WRONG SIZE'}: {len(vectors)} vectors x {len(vectors[0])} dims"
            )
            failures += not ok
        except LLMError as exc:
            failures += 1
            print(f"  PROVIDER ERROR: {exc}")
    print("\nAll good." if failures == 0 else f"\n{failures} check(s) failed.")
    return failures


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", action="store_true", help="only list available models")
    args = parser.parse_args()
    if args.models:
        list_models()
        return
    sys.exit(1 if asyncio.run(check()) else 0)


if __name__ == "__main__":
    main()
