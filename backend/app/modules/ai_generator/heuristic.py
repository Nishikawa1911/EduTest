"""Офлайн (API кілтінсіз) сұрақ генераторы.

Принцип: сұрақ мәтіннің мағыналық құрылымынан құрылады (анықтама, термин, бос орынды толтыру,
ұғымдарды тану, түсіндіру) — «бұл сөйлем материалға сәйкес келе ме?» үлгісі қолданылмайды.
Сұрақ нұсқаулары таңдалған тілде (kk/ru/en), мазмұны материал тілінде қалады.
"""
from __future__ import annotations

import random
import re
from typing import Dict, List, Optional, Tuple

from .analysis import (
    Analysis, Sentence, STOPWORDS, has_word, is_concept, tokens, wmatch,
)

T = {
    "kk": {
        "def_q": "Келесі анықтама қай ұғымға жатады: «{d}»?",
        "term_q": "«{t}» деген не?",
        "cloze": "Сөйлемдегі бос орынға қажетті сөзді таңдаңыз: «{s}»",
        "tf": "Тұжырым дұрыс па: «{s}»",
        "multi": "Үзіндіде қандай ұғымдар аталған? (бірнеше дұрыс жауап) «{s}»",
        "open_def": "«{t}» ұғымын өз сөзіңізбен түсіндіріңіз.",
        "open_rel": "«{a}» және «{b}» ұғымдарының арасындағы байланысты түсіндіріңіз.",
        "multi_sec": "«{s}» бөлімінде қандай ұғымдар анықталады? (бірнеше дұрыс жауап)",
        "true": "Шын", "false": "Жалған",
        "exp_def": "Материалда: {s}",
        "exp_tf_false": "Жалған тұжырым: дұрыс нұсқасы — «{s}»",
    },
    "ru": {
        "def_q": "Какому понятию соответствует определение: «{d}»?",
        "term_q": "Что такое «{t}»?",
        "cloze": "Выберите слово, пропущенное в предложении: «{s}»",
        "tf": "Верно ли утверждение: «{s}»",
        "multi": "Какие понятия упоминаются в отрывке? (несколько верных ответов) «{s}»",
        "open_def": "Объясните своими словами понятие «{t}».",
        "open_rel": "Объясните связь между понятиями «{a}» и «{b}».",
        "multi_sec": "Какие понятия определяются в разделе «{s}»? (несколько верных ответов)",
        "true": "Верно", "false": "Неверно",
        "exp_def": "В материале: {s}",
        "exp_tf_false": "Утверждение неверно: правильный вариант — «{s}»",
    },
    "en": {
        "def_q": "Which concept does this definition describe: “{d}”?",
        "term_q": "What is “{t}”?",
        "cloze": "Choose the word that completes the sentence: “{s}”",
        "tf": "Is the following statement true: “{s}”",
        "multi": "Which concepts are mentioned in the passage? (more than one correct answer) “{s}”",
        "open_def": "Explain the concept “{t}” in your own words.",
        "open_rel": "Explain the relationship between “{a}” and “{b}”.",
        "multi_sec": "Which concepts are defined in the section “{s}”? (more than one correct answer)",
        "true": "True", "false": "False",
        "exp_def": "In the material: {s}",
        "exp_tf_false": "The statement is false: the correct version is “{s}”",
    },
}

# Блум деңгейлері: қиындыққа қарай түрлер бойынша үлестіру
BLOOM_BY_DIFFICULTY = {
    "easy": ["remember", "understand"],
    "medium": ["understand", "apply", "analyze"],
    "hard": ["analyze", "evaluate", "apply"],
}

DEF_RE = re.compile(r"^(?P<term>[^—–:]{2,70}?)\s+[—–]\s+(?P<def>.{20,})$")
DEF_RU = re.compile(r"^(?P<term>[^—–:.]{2,60}?)\s+(?:это|—|является)\s+(?P<def>.{20,})$", re.I)
DEF_EN = re.compile(r"^(?P<term>[A-Z][^.:]{1,50}?)\s+(?:is|are|refers to)\s+(?P<def>.{20,})$")


def _shorten(text: str, limit: int = 140) -> str:
    text = text.strip().rstrip(".;")
    if len(text) <= limit:
        return text
    cut = text[:limit]
    m = max(cut.rfind(","), cut.rfind(" "))
    return (cut[:m] if m > 40 else cut).rstrip(",; ") + "…"


def _good_term(term: str) -> bool:
    words = term.split()
    if not 1 <= len(words) <= 4 or len(term) > 60 or re.search(r"\d|[\[\]()«»\"]", term):
        return False
    if not any(is_concept(w) or (w[:1].isupper() and len(w) >= 3) for w in words):
        return False
    return not term.lower().endswith(("ншісі", "ншысы", "ыншы", "інші", "ыншысы"))


def _split_def(s: Sentence) -> Optional[Tuple[str, str]]:
    for rx in (DEF_RE, DEF_RU, DEF_EN):
        m = rx.match(s.text)
        if m:
            term = m.group("term").strip(" «»\"“”")
            d = m.group("def").strip()
            if _good_term(term) and len(d) >= 20 and not re.search(r"[\[\]{}]|\d{3,}", d[:60]):
                return term, d
    return None


def _key_terms(text: str, an: Analysis, min_len: int = 6) -> List[str]:
    out, seen = [], set()
    for t in tokens(text):
        tl = t.lower()
        if len(t) < min_len or not is_concept(t) or tl in seen:
            continue
        seen.add(tl)
        out.append(t)
    out.sort(key=lambda w: (-an.term_df.get(w.lower(), 0) if an.term_df.get(w.lower(), 0) > 1 else 0, -len(w)))
    return out


def _doc_terms(an: Analysis) -> List[str]:
    return [t for t, n in an.term_df.most_common(250) if len(t) >= 6]


class Builder:
    def __init__(self, an: Analysis, sentences: List[Sentence], language: str, difficulty: str, rng: random.Random):
        self.an = an
        self.pool = sentences
        self.lang = language if language in T else "kk"
        self.t = T[self.lang]
        self.difficulty = difficulty
        self.rng = rng
        self.used: set = set()
        self.defs = [(s, *d) for s in sentences if (d := _split_def(s))]
        self.terms_all = _doc_terms(an)
        self.bloom_cycle = BLOOM_BY_DIFFICULTY.get(difficulty, ["understand"])
        self._bi = 0

    def bloom(self, prefer: Optional[str] = None) -> str:
        if prefer:
            return prefer
        b = self.bloom_cycle[self._bi % len(self.bloom_cycle)]
        self._bi += 1
        return b

    def _q(self, qtype, text, answers, sent: Sentence, explanation, bloom, key_terms, fragment=None):
        return {
            "question_type": qtype,
            "question_text": text,
            "points": 2 if qtype in ("multiple", "open") else 1,
            "source_fragment": (fragment or sent.text)[:600],
            "source_page": sent.page,
            "topic": sent.section,
            "bloom_level": bloom,
            "key_terms": ", ".join(key_terms[:5]),
            "explanation": explanation,
            "answers": answers,
            "_sent": sent.idx,
        }

    def _distract_terms(self, avoid_text: str, n: int, like: str = "") -> List[str]:
        avoid = {w.lower() for w in tokens(avoid_text)}
        cands = [t for t in self.terms_all if t.lower() not in avoid and not any(wmatch(t.lower(), a) for a in avoid)]
        if like:
            def suffix(a: str, b: str) -> int:
                k = 0
                while k < min(len(a), len(b)) and a[-1 - k].lower() == b[-1 - k].lower():
                    k += 1
                return k
            self.rng.shuffle(cands)
            cands.sort(key=lambda t: (-min(suffix(t, like), 3), abs(len(t) - len(like))))
            cands = cands[: n * 3]
        self.rng.shuffle(cands)
        out = []
        for c in cands:
            if c.lower() not in {o.lower() for o in out}:
                out.append(c.capitalize() if like[:1].isupper() else c)
            if len(out) == n:
                break
        return out

    # ---------------------------------------------------------------- single
    def single(self) -> Optional[dict]:
        order = list(range(len(self.defs)))
        self.rng.shuffle(order)
        for i in order:
            s, term, d = self.defs[i]
            key = ("single", s.idx)
            if key in self.used:
                continue
            others = [x for j, x in enumerate(self.defs) if j != i and x[1].lower() != term.lower()]
            if len(others) >= 3:
                self.used.add(key)
                self.rng.shuffle(others)
                if self.rng.random() < 0.5:
                    opts = [term] + [o[1] for o in others[:3]]
                    text = self.t["def_q"].format(d=_shorten(d, 170))
                    bloom = self.bloom("remember")
                else:
                    opts = [_shorten(d, 120)] + [_shorten(o[2], 120) for o in others[:3]]
                    text = self.t["term_q"].format(t=term)
                    bloom = self.bloom("understand")
                return self._q("single", text, self._mk(opts), s, self.t["exp_def"].format(s=s.text), bloom, [term])
        return self.cloze()

    def cloze(self) -> Optional[dict]:
        cand = [s for s in self.pool if ("cloze", s.idx) not in self.used]
        self.rng.shuffle(cand)
        for s in cand:
            kts = _key_terms(s.text, self.an)
            kts = [k for k in kts if self.an.term_df.get(k.lower(), 0) >= 1 and s.text.count(k) == 1]
            if not kts:
                continue
            target = kts[0]
            dis = self._distract_terms(s.text, 3, like=target)
            if len(dis) < 3:
                continue
            self.used.add(("cloze", s.idx))
            blank = s.text.replace(target, "_____", 1)
            return self._q("single", self.t["cloze"].format(s=blank), self._mk([target] + dis), s,
                           self.t["exp_def"].format(s=s.text), self.bloom("apply"), [target])
        return None

    # ----------------------------------------------------------- true/false
    def true_false(self) -> Optional[dict]:
        cand = [s for s in self.pool if ("tf", s.idx) not in self.used]
        self.rng.shuffle(cand)
        for s in cand:
            kts = [k for k in _key_terms(s.text, self.an) if s.text.count(k) == 1]
            make_false = self.rng.random() < 0.5
            if make_false and kts:
                target = kts[0]
                dis = self._distract_terms(s.text, 1, like=target)
                if not dis:
                    continue
                stmt = s.text.replace(target, dis[0], 1)
                if stmt == s.text:
                    continue
                self.used.add(("tf", s.idx))
                ans = [(self.t["true"], False), (self.t["false"], True)]
                return self._q("true_false", self.t["tf"].format(s=stmt), self._mk2(ans), s,
                               self.t["exp_tf_false"].format(s=s.text), self.bloom("analyze"), [target], fragment=s.text)
            self.used.add(("tf", s.idx))
            ans = [(self.t["true"], True), (self.t["false"], False)]
            return self._q("true_false", self.t["tf"].format(s=s.text), self._mk2(ans), s,
                           self.t["exp_def"].format(s=s.text), self.bloom("understand"), kts[:2])
        return None

    # -------------------------------------------------------------- multiple
    def multiple(self) -> Optional[dict]:
        q = self._multiple_by_section()
        if q:
            return q
        return self._multiple_by_fragment()

    def _multiple_by_section(self) -> Optional[dict]:
        """«X бөлімінде қандай ұғымдар анықталады?» — дұрыстар сол бөлімнің анықтамалары, қателер басқа бөлімдердің."""
        by_sec: Dict[str, list] = {}
        for item in self.defs:
            if item[0].section:
                by_sec.setdefault(item[0].section, []).append(item)
        secs = [k for k, v in by_sec.items() if len(v) >= 2 and ("multisec", k) not in self.used]
        self.rng.shuffle(secs)
        for sec in secs:
            others = [it for k, v in by_sec.items() if k != sec for it in v]
            terms_in = {it[1].lower() for it in by_sec[sec]}
            others = [it for it in others if it[1].lower() not in terms_in]
            if len(others) < 2:
                continue
            n_correct = 3 if len(by_sec[sec]) >= 3 and self.rng.random() < 0.5 else 2
            right = self.rng.sample(by_sec[sec], n_correct)
            wrong = self.rng.sample(others, min(len(others), 5 - n_correct if n_correct == 2 else 2))
            if len(right) + len(wrong) < 4:
                continue
            self.used.add(("multisec", sec))
            pairs = [(it[1], True) for it in right] + [(it[1], False) for it in wrong]
            first = right[0][0]
            expl = " ".join(it[0].text for it in right)[:500]
            return self._q("multiple", self.t["multi_sec"].format(s=sec), self._mk2(pairs), first,
                           self.t["exp_def"].format(s=expl), self.bloom("analyze"), [it[1] for it in right],
                           fragment=first.text)
        return None

    def _multiple_by_fragment(self) -> Optional[dict]:
        cand = [s for s in self.pool if ("multi", s.idx) not in self.used]
        self.rng.shuffle(cand)
        for s in cand:
            # 1–2 көрші сөйлемді қосып үзінді құрамыз
            nxt = next((x for x in self.pool if x.idx == s.idx + 1), None)
            frag = s.text if (not nxt or nxt.page != s.page or nxt.section != s.section or len(s.text) > 160) else f"{s.text} {nxt.text}"
            kts = [k for k in _key_terms(frag, self.an) if frag.count(k) == 1]
            if len(kts) < 3:
                continue
            n_correct = 3 if len(kts) >= 4 and self.rng.random() < 0.4 else 2
            correct = kts[:n_correct]
            dis = self._distract_terms(frag, 4 - n_correct + 1, like=correct[0])
            if len(dis) < 4 - n_correct + 1:
                continue
            opts_list = [(c, True) for c in correct] + [(d, False) for d in dis[: 5 - n_correct]]
            self.used.add(("multi", s.idx))
            return self._q("multiple", self.t["multi"].format(s=_shorten(frag, 260)), self._mk2(opts_list), s,
                           self.t["exp_def"].format(s=frag), self.bloom("analyze"), correct, fragment=frag)
        return None

    # ------------------------------------------------------------------ open
    def open(self) -> Optional[dict]:
        order = list(range(len(self.defs)))
        self.rng.shuffle(order)
        for i in order:
            s, term, d = self.defs[i]
            if ("open", s.idx) in self.used:
                continue
            self.used.add(("open", s.idx))
            ref = s.text
            kts = [k for k in _key_terms(d, self.an)][:4]
            return self._q("open", self.t["open_def"].format(t=term), [{"answer_text": ref, "is_correct": True}], s,
                           self.t["exp_def"].format(s=s.text), self.bloom("understand"), [term] + kts)
        cand = [s for s in self.pool if ("open", s.idx) not in self.used and len(s.text) > 70]
        self.rng.shuffle(cand)
        for s in cand:
            kts = [k for k in _key_terms(s.text, self.an)]
            if len(kts) < 2:
                continue
            self.used.add(("open", s.idx))
            return self._q("open", self.t["open_rel"].format(a=kts[0], b=kts[1]),
                           [{"answer_text": s.text, "is_correct": True}], s,
                           self.t["exp_def"].format(s=s.text), self.bloom("analyze"), kts[:4])
        return None

    # ----------------------------------------------------------------- utils
    def _mk(self, opts: List[str]) -> List[dict]:
        """opts[0] — дұрыс жауап. Нұсқалар араластырылады."""
        items = [{"answer_text": o, "is_correct": i == 0} for i, o in enumerate(opts)]
        self.rng.shuffle(items)
        return items

    def _mk2(self, pairs: List[Tuple[str, bool]]) -> List[dict]:
        items = [{"answer_text": t, "is_correct": c} for t, c in pairs]
        if len(items) > 2:
            self.rng.shuffle(items)
        return items

    def make(self, qtype: str) -> Optional[dict]:
        fn = {"single": self.single, "multiple": self.multiple, "true_false": self.true_false, "open": self.open}[qtype]
        q = fn()
        return q


def generate_heuristic(an: Analysis, sentences: List[Sentence], count: int, difficulty: str, language: str,
                       question_types: List[str], seed: Optional[int] = None) -> List[dict]:
    rng = random.Random(seed)
    b = Builder(an, sentences, language, difficulty, rng)
    types = list(dict.fromkeys(question_types)) or ["single"]
    plan = [types[i % len(types)] for i in range(count)]
    questions: List[dict] = []
    for qt in plan:
        q = b.make(qt)
        if q is None:
            # басқа түрмен толықтыруға тырысамыз
            for alt in types + ["single", "true_false"]:
                q = b.make(alt)
                if q:
                    break
        if q:
            questions.append(q)
    return questions


def regenerate_one(an: Analysis, sentences: List[Sentence], qtype: str, difficulty: str, language: str,
                   exclude_sentences: set, seed: Optional[int] = None) -> Optional[dict]:
    rng = random.Random(seed)
    b = Builder(an, sentences, language, difficulty, rng)
    for idx in exclude_sentences:
        for k in ("single", "cloze", "tf", "multi", "open"):
            b.used.add((k, idx))
    return b.make(qtype)
