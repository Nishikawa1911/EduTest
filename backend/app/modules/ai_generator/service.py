"""AI тест генерациясының басты логикасы.

Қадамдар: материалды талдау → тақырып бойынша үзінділерді таңдау → генерация (LLM немесе офлайн)
→ бағдарламалық валидация → тек жарамсыз сұрақтарды қайта генерациялау (≤3 әрекет) → нәтиже.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from app.modules.ai_generator.analysis import (
    Analysis, Sentence, build_analysis, find_topic_sentences,
)
from app.modules.ai_generator.heuristic import generate_heuristic, regenerate_one
from app.modules.ai_generator.llm import LLMError, build_prompt, call_llm, provider_ready
from app.modules.ai_generator.validator import coerce_question, validate_all

log = logging.getLogger("edutest.ai")
MAX_RETRIES = 3
Progress = Callable[[int, int], None]


class GenerationError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass
class GenerationResult:
    questions: List[Dict[str, Any]]
    mode: str                                  # gemini / openai / demo
    warnings: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)


def _noop(stage: int, pct: int) -> None:
    pass


def analyze_material(text: str) -> Analysis:
    return build_analysis(text or "")


def _context_for_llm(pool: List[Sentence], limit: int = 12000) -> str:
    out, size, last = [], 0, None
    for s in pool:
        mark = f"[{s.page}] " if s.page and s.page != last else ""
        last = s.page
        piece = f"{mark}{s.text}"
        if size + len(piece) > limit:
            break
        out.append(piece)
        size += len(piece) + 1
    return "\n".join(out)


def _finalize(questions: List[Dict[str, Any]], count: int) -> List[Dict[str, Any]]:
    out = []
    for i, q in enumerate(questions[:count], start=1):
        q = {k: v for k, v in q.items() if not k.startswith("_")}
        q["order_no"] = i
        out.append(q)
    return out


async def generate_questions(
    text: str,
    topic: str,
    question_count: int,
    difficulty: str,
    language: str,
    question_types: List[str],
    progress: Progress = _noop,
) -> GenerationResult:
    warnings: List[str] = []
    progress(2, 15)
    an = await asyncio.to_thread(build_analysis, text or "")
    if len(an.sentences) < 3:
        raise GenerationError("material_too_short")

    topic = (topic or "").strip()
    pool = find_topic_sentences(an, topic)
    if topic and len(pool) < 2:
        raise GenerationError("topic_not_found")
    progress(2, 30)

    types = [t for t in dict.fromkeys(question_types)] or ["single"]
    provider = provider_ready()
    good: List[Dict[str, Any]] = []
    mode = "demo"

    # ------------------------------------------------------------ LLM жолы
    if provider:
        progress(3, 40)
        context = _context_for_llm(pool)
        material_for_check = text
        had_success = False
        for attempt in range(1, MAX_RETRIES + 1):
            need = question_count - len(good)
            if need <= 0:
                break
            note = ""
            if good:
                note = "Do NOT repeat these questions:\n" + "\n".join(f"- {q['question_text'][:120]}" for q in good)
            prompt = build_prompt(context, topic, need, difficulty, language, types, note)
            try:
                raw = await call_llm(prompt, provider)
            except Exception as exc:  # желі/квота/JSON қатесі
                log.warning("LLM attempt %s failed: %s", attempt, type(exc).__name__)
                continue
            had_success = True
            cand = [coerce_question(q) for q in raw.get("questions", []) if isinstance(q, dict)]
            ok, bad = validate_all(good + cand, material_for_check)
            good = ok
            progress(4, 40 + attempt * 15)
        if good:
            mode = provider
        if not had_success and not good:
            warnings.append("ai_fallback")   # API қолжетімсіз → офлайн қозғалтқыш

    # ---------------------------------------------------- офлайн (немесе толықтыру)
    if len(good) < question_count:
        progress(3, 70)
        missing = question_count - len(good)
        fresh = await asyncio.to_thread(
            generate_heuristic, an, pool, missing + 2, difficulty, language, types
        )
        used_sent = set()
        merged, bad = validate_all(good + [coerce_with_meta(q) for q in fresh], text)
        good = merged
        progress(4, 85)
        # тек жарамсыз сұрақтарды қайта генерациялау (≤3 әрекет)
        tries = 0
        while len(good) < question_count and tries < MAX_RETRIES:
            tries += 1
            qtype = types[len(good) % len(types)]
            q = await asyncio.to_thread(
                regenerate_one, an, pool, qtype, difficulty, language,
                {s.idx for s in pool[: len(good)]}, tries * 17,
            )
            if not q:
                break
            merged, _ = validate_all(good + [coerce_with_meta(q)], text)
            good = merged
        if mode != "demo" and good:
            pass
    if not good:
        raise GenerationError("generation_failed")

    if len(good) < question_count:
        warnings.append("fewer_questions")
    if mode == "demo" and an.language != language:
        warnings.append("content_language")
    progress(4, 95)
    return GenerationResult(questions=_finalize(good, question_count), mode=mode,
                            warnings=warnings, topics=an.topics)


def coerce_with_meta(q: Dict[str, Any]) -> Dict[str, Any]:
    """Офлайн генератордың сұрағы қазірдің өзінде дұрыс пішінді; тек ішкі кілттерді сақтаймыз."""
    c = coerce_question(q)
    c["_sent"] = q.get("_sent")
    return c


async def regenerate_single_question(
    text: str, topic: str, difficulty: str, language: str, question_type: str, avoid_texts: List[str],
) -> Dict[str, Any]:
    """Редактордағы «қайта генерациялау»: тек бір сұрақ."""
    an = build_analysis(text or "")
    pool = find_topic_sentences(an, topic)
    if len(pool) < 2:
        raise GenerationError("topic_not_found" if topic else "material_too_short")
    provider = provider_ready()
    if provider:
        for _ in range(MAX_RETRIES):
            try:
                note = "Do NOT repeat:\n" + "\n".join(f"- {t[:120]}" for t in avoid_texts[:20])
                raw = await call_llm(build_prompt(_context_for_llm(pool), topic, 1, difficulty, language,
                                                   [question_type], note), provider)
                cand = [coerce_question(q) for q in raw.get("questions", []) if isinstance(q, dict)]
                ok, _ = validate_all(cand, text)
                if ok:
                    return ok[0]
            except Exception:
                continue
    avoid = set()
    for s in pool:
        if any(s.text[:40] in t or t[:30] in s.text for t in avoid_texts):
            avoid.add(s.idx)
    for i in range(MAX_RETRIES + 2):
        q = regenerate_one(an, pool, question_type, difficulty, language, avoid, i * 31 + 7)
        if not q:
            break
        ok, _ = validate_all([coerce_with_meta(q)], text)
        if ok and ok[0]["question_text"] not in avoid_texts:
            return ok[0]
    raise GenerationError("generation_failed")
