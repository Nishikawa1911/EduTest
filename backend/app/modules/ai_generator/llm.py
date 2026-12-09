"""Gemini / OpenAI клиенті. API кілті тек ортаның айнымалыларынан (.env) оқылады."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import httpx

from app.core.config import settings

LANG_NAMES = {"kk": "Kazakh (қазақ тілі)", "ru": "Russian (русский язык)", "en": "English"}
BLOOM = {
    "easy": "Remember / Understand (recall facts, explain definitions)",
    "medium": "Understand / Apply / Analyze (use concepts in a situation, compare)",
    "hard": "Analyze / Evaluate (cause-effect, justify, judge)",
}


class LLMError(Exception):
    pass


def provider_ready() -> str:
    """Қолжетімді провайдер атауы немесе ''."""
    p = settings.AI_PROVIDER.lower().strip()
    if p == "gemini" and settings.GEMINI_API_KEY and "your-" not in settings.GEMINI_API_KEY:
        return "gemini"
    if p == "openai" and settings.OPENAI_API_KEY and "your-" not in settings.OPENAI_API_KEY:
        return "openai"
    return ""


def build_prompt(context: str, topic: str, count: int, difficulty: str, language: str,
                 question_types: List[str], extra_note: str = "") -> str:
    lang = LANG_NAMES.get(language, "Kazakh")
    topic_rule = (
        f'Create questions ONLY about the topic "{topic}". Ignore all material that is not about this topic.'
        if topic else "Cover the main content of the material evenly."
    )
    return f"""You are an expert teacher and assessment designer.
Write EXACTLY {count} quiz questions based ONLY on the study material below. Output language for ALL
questions, options, explanations: {lang}. (If the material is in another language, translate faithfully;
"source_fragment" must stay a verbatim excerpt of the material in its original language.)

{topic_rule}
Difficulty "{difficulty}" → Bloom's taxonomy: {BLOOM.get(difficulty)}.
Allowed question types: {", ".join(question_types)} (distribute them roughly evenly).

STRICT RULES
- Never invent facts that are not in the material. No "does this sentence match the material?" questions.
- Every question tests understanding of a concept/term/relationship/process/cause-effect, not sentence matching.
- single: exactly 4 options, exactly 1 correct. Distractors must be plausible and of similar length.
- multiple: 4 or 5 options, 2 or 3 correct.
- true_false: exactly 2 options (true/false), exactly 1 correct; the statement must be unambiguous.
- open: ONE option = reference answer (is_correct=true), 1-3 sentences.
- No duplicate questions. Each question has "source_fragment" (verbatim sentence(s) from the material,
  max 400 chars), "source_page" (e.g. "3-бет"/"2-слайд"/"" if unknown), "topic", "bloom_level"
  (remember|understand|apply|analyze|evaluate), "key_terms" (list of 2-5 terms) and "explanation".
{extra_note}
Return ONLY JSON: {{"questions":[{{"question_type":"single","question_text":"...","source_fragment":"...",
"source_page":"","topic":"...","bloom_level":"understand","key_terms":["..."],"explanation":"...",
"answers":[{{"answer_text":"...","is_correct":true}}]}}]}}

STUDY MATERIAL:
{context}
"""


def _json_from(raw: str) -> Dict[str, Any]:
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    return json.loads(s)


async def call_llm(prompt: str, provider: str) -> Dict[str, Any]:
    async with httpx.AsyncClient(timeout=60.0) as client:
        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
            resp = await client.post(
                url, headers={"x-goog-api-key": settings.GEMINI_API_KEY},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}},
            )
            resp.raise_for_status()
            return _json_from(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={"model": settings.OPENAI_MODEL, "temperature": 0.3,
                  "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": "You generate structured quizzes strictly as JSON."},
                               {"role": "user", "content": prompt}]},
        )
        resp.raise_for_status()
        return _json_from(resp.json()["choices"][0]["message"]["content"])
