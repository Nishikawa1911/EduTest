"""Бағдарламалық валидация: AI/heuristic шығарған әр сұрақ тексеріледі (4-бөлім ережелері)."""
from __future__ import annotations

from typing import Any, Dict, List

from .analysis import contains_banned, fragment_in_material, normalize

VALID_TYPES = ("single", "multiple", "true_false", "open")


def coerce_question(raw: Dict[str, Any]) -> Dict[str, Any]:
    """LLM жауабын біркелкі пішінге келтіреді."""
    answers = []
    for a in raw.get("answers") or []:
        if isinstance(a, dict):
            txt = str(a.get("answer_text", "")).strip()
            if txt:
                answers.append({"answer_text": txt[:500], "is_correct": bool(a.get("is_correct"))})
    kt = raw.get("key_terms", "")
    if isinstance(kt, list):
        kt = ", ".join(str(x) for x in kt)
    qtype = raw.get("question_type", "single")
    return {
        "question_type": qtype if qtype in VALID_TYPES else "single",
        "question_text": str(raw.get("question_text", "")).strip(),
        "points": 2 if qtype in ("multiple", "open") else 1,
        "source_fragment": str(raw.get("source_fragment", "")).strip()[:600],
        "source_page": str(raw.get("source_page", "") or "").strip()[:40],
        "topic": str(raw.get("topic", "") or "").strip()[:200],
        "bloom_level": str(raw.get("bloom_level", "") or "").strip().lower()[:20],
        "key_terms": str(kt)[:400],
        "explanation": str(raw.get("explanation", "")).strip()[:600],
        "answers": answers,
    }


def validate_question(q: Dict[str, Any], material_text: str, seen: set) -> List[str]:
    """Қателер кодтарының тізімін қайтарады (бос тізім = сұрақ жарамды)."""
    errs: List[str] = []
    text = q.get("question_text", "")
    if len(text) < 10:
        errs.append("too_short")
    if contains_banned(text):
        errs.append("banned_pattern")
    norm = normalize(text)
    if norm in seen:
        errs.append("duplicate")

    answers = q.get("answers", [])
    qtype = q.get("question_type")
    n_correct = sum(1 for a in answers if a["is_correct"])
    texts = [normalize(a["answer_text"]) for a in answers]

    if qtype in ("single", "multiple", "true_false") and len(set(texts)) != len(texts):
        errs.append("duplicate_options")
    if any(contains_banned(a["answer_text"]) for a in answers):
        errs.append("banned_pattern")

    if qtype == "single":
        if len(answers) != 4:
            errs.append("single_needs_4_options")
        if n_correct != 1:
            errs.append("single_needs_1_correct")
    elif qtype == "multiple":
        if not 4 <= len(answers) <= 5:
            errs.append("multiple_needs_4_5_options")
        if not 2 <= n_correct <= 3:
            errs.append("multiple_needs_2_3_correct")
    elif qtype == "true_false":
        if len(answers) != 2:
            errs.append("tf_needs_2_options")
        if n_correct != 1:
            errs.append("tf_needs_1_correct")
    elif qtype == "open":
        if n_correct < 1 or len(answers[0]["answer_text"] if answers else "") < 5:
            errs.append("open_needs_reference")
    else:
        errs.append("bad_type")

    frag = q.get("source_fragment", "")
    if not frag:
        errs.append("no_source")
    elif material_text and not fragment_in_material(frag, material_text):
        errs.append("source_not_in_material")
    if not errs:
        seen.add(norm)
    return errs


def validate_all(questions: List[Dict[str, Any]], material_text: str) -> tuple[List[Dict[str, Any]], List[int]]:
    """(жарамдылар, жарамсыз индекстер). Жарамдылар қайта нөмірленбейді."""
    seen: set = set()
    bad: List[int] = []
    good: List[Dict[str, Any]] = []
    for i, q in enumerate(questions):
        if validate_question(q, material_text, seen):
            bad.append(i)
        else:
            good.append(q)
    return good, bad
