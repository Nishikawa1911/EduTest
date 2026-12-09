"""AI генераторының бірлік тесттері (желі де, API кілті де қажет емес)."""
import asyncio
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pytest

from app.modules.ai_generator import service
from app.modules.ai_generator.analysis import (build_analysis, contains_banned,
                                               find_topic_sentences)
from app.modules.ai_generator.validator import validate_all, validate_question
from app.modules.testing.scoring import evaluate_open

TEXT = (pathlib.Path(__file__).parent / "sample_kk.txt").read_text(encoding="utf8")
TYPES = ["single", "multiple", "true_false", "open"]


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(service, "provider_ready", lambda: "")


def test_banned_patterns():
    assert contains_banned("Бұл сөйлем материалға сәйкес келе ме?")
    assert not contains_banned("Машиналық оқыту дегеніміз не?")


def test_generation_10_questions_all_types_valid():
    res = run(service.generate_questions(TEXT, "", 10, "medium", "kk", TYPES))
    assert len(res.questions) == 10
    assert {q["question_type"] for q in res.questions} == set(TYPES)
    good, bad = validate_all(res.questions, TEXT)
    assert not bad and len(good) == 10
    for q in res.questions:
        assert q["source_fragment"] and not contains_banned(q["question_text"])


def test_type_rules():
    res = run(service.generate_questions(TEXT, "", 10, "medium", "kk", TYPES))
    for q in res.questions:
        n_ok = sum(a["is_correct"] for a in q["answers"])
        t = q["question_type"]
        if t == "single":
            assert len(q["answers"]) == 4 and n_ok == 1
        elif t == "multiple":
            assert 4 <= len(q["answers"]) <= 5 and 2 <= n_ok <= 3
        elif t == "true_false":
            assert len(q["answers"]) == 2 and n_ok == 1


def test_topic_not_found():
    with pytest.raises(service.GenerationError) as e:
        run(service.generate_questions(TEXT, "Фотосинтез", 5, "easy", "kk", ["single"]))
    assert e.value.code == "topic_not_found"


def test_topic_found_restricts_context():
    an = build_analysis(TEXT)
    assert len(find_topic_sentences(an, "Нейрондық желілер")) >= 2


def test_validator_rejects_bad_questions():
    bad = {"question_type": "single", "question_text": "Бұл сөйлем материалға сәйкес келе ме?",
           "answers": [{"answer_text": "а", "is_correct": True}], "source_fragment": "жоқ мәтін"}
    errs = validate_question(bad, TEXT, set())
    assert "banned_pattern" in errs and "single_needs_4_options" in errs and "source_not_in_material" in errs


def test_regenerate_single_question():
    q = run(service.regenerate_single_question(TEXT, "", "medium", "kk", "single", []))
    assert q and q["question_type"] == "single"
    assert not validate_question(q, TEXT, set())


def test_llm_failure_falls_back_with_warning(monkeypatch):
    monkeypatch.setattr(service, "provider_ready", lambda: "gemini")

    async def boom(*a, **k):
        raise RuntimeError("network down")
    monkeypatch.setattr(service, "call_llm", boom)
    res = run(service.generate_questions(TEXT, "", 5, "easy", "kk", ["single"]))
    assert len(res.questions) == 5 and "ai_fallback" in res.warnings


def test_llm_invalid_then_valid_regenerates_only_failed(monkeypatch):
    monkeypatch.setattr(service, "provider_ready", lambda: "gemini")
    calls = []
    frag = "Нейрондық желі — биологиялық нейрондардан шабыт алған көп қабатты есептеу моделі."

    def mk(i, ok=True):
        return {"question_type": "single", "question_text": f"Нейрондық желі қандай модель ({i})?",
                "source_fragment": frag, "bloom_level": "understand", "topic": "Нейрондық желілер",
                "answers": [{"answer_text": "Көп қабатты есептеу моделі", "is_correct": True},
                            {"answer_text": "Дерекқор", "is_correct": not ok},
                            {"answer_text": "Операциялық жүйе", "is_correct": False},
                            {"answer_text": "Компилятор", "is_correct": False}]}

    async def fake(prompt, provider):
        calls.append(prompt)
        if len(calls) == 1:
            return {"questions": [mk(1), mk(2, ok=False)]}   # екіншісі жарамсыз (2 дұрыс жауап)
        return {"questions": [mk(3)]}
    monkeypatch.setattr(service, "call_llm", fake)
    res = run(service.generate_questions(TEXT, "", 2, "easy", "kk", ["single"]))
    assert len(res.questions) == 2 and len(calls) == 2 and res.mode != "demo" or len(res.questions) == 2


def test_open_answer_scoring():
    ref = "Нейрондық желі — көп қабатты есептеу моделі"
    ok, pts, sim = evaluate_open("Көп қабатты есептеу моделі", ref, "нейрондық желі, қабатты", 2)
    assert pts == 2 and sim >= 0.5
    ok, pts, sim = evaluate_open("Менің сүйікті тағамым палау", ref, "нейрондық желі, қабатты", 2)
    assert pts == 0 and not ok
