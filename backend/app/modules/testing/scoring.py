"""Ашық сұрақтарды мағыналық бағалау: эталон жауаппен және кілт терминдермен салыстыру (0–1)."""
from __future__ import annotations

import re
from typing import Tuple

from app.modules.ai_generator.analysis import content_stems, has_word

FULL_THRESHOLD = 0.5
PARTIAL_THRESHOLD = 0.28


def similarity(user_text: str, reference: str, key_terms: str = "") -> float:
    """Эталон жауаптың мазмұнды сөздерінің қаншасы пайдаланушы жауабында (жалғауларға тәуелсіз) кездеседі."""
    u = set(content_stems(user_text or ""))
    ref = [w for w in dict.fromkeys(content_stems(reference or "")) if len(w) > 3]
    if not u or not ref:
        return 0.0
    recall = sum(1 for w in ref if has_word(u, w)) / len(ref)
    terms = [t.strip().lower() for t in re.split(r"[,;]", key_terms or "") if t.strip()]
    if terms:
        cov = sum(1 for t in terms if has_word(u, t.split()[0])) / len(terms)
        score = 0.6 * recall + 0.4 * cov
    else:
        score = recall
    # өте қысқа «жауап» эталонды жай ғана бөлшектеп алғанымен толық санала бермейді
    if len(u) < 2:
        score = min(score, 0.25)
    return round(min(score, 1.0), 3)


def evaluate_open(user_text: str, reference: str, key_terms: str, max_points: int) -> Tuple[bool, int, float]:
    """(is_correct, earned_points, similarity)."""
    if len((user_text or "").strip()) < 3:
        return False, 0, 0.0
    if not (reference or "").strip():
        return True, max_points, 1.0
    sim = similarity(user_text, reference, key_terms)
    if sim >= FULL_THRESHOLD:
        return True, max_points, sim
    if sim >= PARTIAL_THRESHOLD:
        return False, max(1, max_points // 2), sim
    return False, 0, sim
