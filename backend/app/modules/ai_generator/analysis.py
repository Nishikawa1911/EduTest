"""Материалды талдау: бөлімдерге бөлу, тақырыптарды анықтау, тақырып бойынша үзінділерді табу.

Бұл модуль LLM-ге де, офлайн (heuristic) генераторға да ортақ.
Қазақ тілі — жалғамалы тіл, сондықтан сөздерді салыстыруда қысқа префикс-түбір (stem) қолданылады.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PAGE_MARK = re.compile(r"^\[(Бет|Слайд|Page|Slide)\s+(\d+)\]\s*$", re.M)
WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁёӘәІіҢңҒғҮүҰұҚқӨөҺһ0-9]+(?:[-'][A-Za-zА-Яа-яӘәІіҢңҒғҮүҰұҚқӨөҺһ]+)*")
KK_LETTERS = set("әіңғүұқөһӘІҢҒҮҰҚӨҺ")

STOPWORDS = set("""
және мен бен пен да де та те не деп бұл сол осы ол олар үшін туралы арқылы сияқты болып болады болған болуы
бір екі үш бар жоқ ең өте тағы немесе яғни себебі сондықтан алайда бірақ кейін дейін кезінде кезде барлық әр
как это что для при или также который которая которые является были быть может можно если него она они его
the and for that with this from are was were been have has can will not but its their they which such into
""".split())

# Сұрақ мәтінінде мүлдем болмауы тиіс «жалған» үлгілер (спецификация 4-бөлім)
BANNED_PATTERNS = [
    r"материалға\s+сәйкес\s+келе\s+ме",
    r"мәтінге\s+сәйкес\s+келе\s+ме",
    r"сәйкес\s+келе\s+ме\?",
    r"соответству\w+\s+(ли\s+)?(данному\s+)?материал",
    r"does\s+(this|the)\s+(sentence|statement)\s+(match|correspond)",
    r"match(es)?\s+the\s+material",
    r"is\s+this\s+sentence\s+consistent",
]


def detect_language(text: str) -> str:
    sample = text[:6000]
    kk = sum(1 for ch in sample if ch in KK_LETTERS)
    cyr = sum(1 for ch in sample if "а" <= ch.lower() <= "я" or ch in "ёЁ")
    lat = sum(1 for ch in sample if "a" <= ch.lower() <= "z")
    if cyr + lat == 0:
        return "kk"
    if lat > cyr:
        return "en"
    return "kk" if kk >= max(3, cyr * 0.01) else "ru"


_VERB_END = ("ады", "еді", "ады", "ілді", "ылды", "ған", "ген", "қан", "кен", "атын", "етін", "йтін", "ытын", "ітін",
             "ып", "іп", "уда", "ыңыз", "іңіз", "ать", "ять", "еть", "ует", "ает", "ется", "ются", "ются", "ing", "ed", "ly",
             "ый", "ий", "ой", "ая", "яя", "ое", "ее", "ые", "ие", "ным", "ных", "ого", "ему", "ыша", "нші", "ншы")
GENERIC = set("""көрсетіледі қолданылады сипаттамасы арналған жүйесінің жүйенің негізгі сондықтан біріншіден екіншіден
үшіншіден төртіншіден мысалы нәтижесі нәтиже әдісі әдіс кезеңі кезеңде бөлімі бөлімде тарауда бірінші екінші үшінші
төртінші бесінші также является который называется following example""".split())


def is_concept(word: str) -> bool:
    """Ұғым (зат есім тәрізді) сөз ме: етістік/сын есім жалғауларын, жалпы сөздерді, цифрлы сөздерді қабылдамайды."""
    w = word.lower()
    if len(w) < 5 or not w.replace("-", "").isalpha() or w in STOPWORDS or w in GENERIC:
        return False
    if w.endswith(_VERB_END):
        return False
    return True


def stem(word: str) -> str:
    w = word.lower()
    if len(w) <= 4:
        return w
    return w[:5] if len(w) <= 8 else w[:6]


def tokens(text: str) -> List[str]:
    return [m.group(0) for m in WORD_RE.finditer(text)]


def content_stems(text: str) -> List[str]:
    """Мазмұнды сөздер (кіші әріпті). Салыстыру wmatch арқылы — жалғауларға тәуелсіз."""
    return [t.lower() for t in tokens(text) if t.lower() not in STOPWORDS and len(t) > 2]


def wmatch(a: str, b: str) -> bool:
    """Екі сөз бір түбірден ме: ортақ префикс (≤6 таңба) қысқа сөздің ұзындығымен тең және ≥4."""
    if a == b:
        return True
    k = min(len(a), len(b), 6)
    return k >= 4 and a[:k] == b[:k]


def has_word(words, tw: str) -> bool:
    return any(wmatch(tw, w) for w in words)


@dataclass
class Sentence:
    idx: int
    text: str
    page: str = ""          # «6-бет», «3-слайд» немесе ""
    section: str = ""       # жақын тақырып (heading)
    stems: set = field(default_factory=set)


@dataclass
class Analysis:
    sentences: List[Sentence]
    headings: List[Tuple[str, str]]       # (heading, page)
    term_df: Counter                       # термин → сөйлем саны
    language: str
    topics: List[str]


def _page_label(kind: str, num: str) -> str:
    return f"{num}-слайд" if kind in ("Слайд", "Slide") else f"{num}-бет"


def _is_heading(line: str) -> bool:
    s = line.strip()
    if not (3 <= len(s) <= 90):
        return False
    if s[-1] in ".!?;,":
        return False
    words = s.split()
    if len(words) > 10:
        return False
    if re.match(r"^\d+(\.\d+)*[.)]?\s+\S", s):
        return True
    letters = [c for c in s if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7 and len(words) <= 8:
        return True
    return len(words) <= 6 and s[0].isupper() and not s.endswith(("—", "-"))


def _clean_sentence(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip(" \t-•·")
    s = re.sub(r"^\d+(\.\d+)*[.)]\s+", "", s)
    return s


_SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁӘІҢҒҮҰҚӨҺ0-9«\"“(])")


def build_analysis(text: str) -> Analysis:
    sentences: List[Sentence] = []
    headings: List[Tuple[str, str]] = []
    page = ""
    section = ""
    idx = 0
    buf: List[str] = []

    def flush():
        nonlocal idx, buf
        if not buf:
            return
        para = " ".join(buf)
        buf = []
        for raw in _SENT_SPLIT.split(para):
            s = _clean_sentence(raw)
            if len(s) < 35 or len(s) > 320:
                continue
            if re.search(r"[{}<>=\\]|\(\)|->|=>|\w\.\w+\(|\"\s*:", s) or s.count("|") > 1:
                continue
            digits = sum(c.isdigit() for c in s)
            if digits / max(len(s), 1) > 0.25:
                continue
            letters = [c for c in s if c.isalpha()]
            if not letters or sum(c.isupper() for c in letters) / len(letters) > 0.6:
                continue
            sent = Sentence(idx=idx, text=s, page=page, section=section, stems=set(content_stems(s)))
            sentences.append(sent)
            idx += 1

    for line in text.splitlines():
        m = PAGE_MARK.match(line.strip())
        if m:
            flush()
            page = _page_label(m.group(1), m.group(2))
            continue
        ln = line.strip()
        if not ln:
            flush()
            continue
        if _is_heading(ln):
            flush()
            section = re.sub(r"^\d+(\.\d+)*[.)]?\s+", "", ln).strip()
            headings.append((section, page))
            continue
        buf.append(ln)
    flush()

    term_df: Counter = Counter()
    for s in sentences:
        for t in set(tokens(s.text)):
            if is_concept(t):
                term_df[t.lower()] += 1

    lang = detect_language(text)
    topics = suggest_topics(sentences, headings)
    return Analysis(sentences=sentences, headings=headings, term_df=term_df, language=lang, topics=topics)


def suggest_topics(sentences: List[Sentence], headings: List[Tuple[str, str]], limit: int = 12) -> List[str]:
    """Тақырыптар: алдымен тақырыптық жолдар (heading), жетіспесе жиі кездесетін терминдер."""
    out: List[str] = []
    seen = set()
    for h, _ in headings:
        key = h.lower()
        if key not in seen and 3 <= len(h) <= 70:
            seen.add(key)
            out.append(h)
    if len(out) < limit:
        c: Counter = Counter()
        for s in sentences:
            for t in set(tokens(s.text)):
                tl = t.lower()
                if len(t) >= 6 and tl not in STOPWORDS and not t.isdigit():
                    c[tl] += 1
        used = {stem(o.split()[0]) for o in out if o}
        for term, n in c.most_common(60):
            if n < 3:
                break
            if stem(term) in used:
                continue
            used.add(stem(term))
            out.append(term.capitalize())
            if len(out) >= limit:
                break
    return out[:limit]


def find_topic_sentences(an: Analysis, topic: str, window: int = 2) -> List[Sentence]:
    """Тақырыпқа қатысты сөйлемдерді табады. Тақырып көрсетілмесе — барлығы.

    Сәйкестік: тақырыптағы мазмұнды сөздердің түбірлерінің кемінде ~60%-ы
    сөйлемде (немесе heading-інде) кездесуі керек. Бір сөзді тақырыпта — бұл түбір сөйлемде болуы.
    """
    topic = (topic or "").strip()
    if not topic:
        return list(an.sentences)
    t_stems = list(dict.fromkeys(content_stems(topic)))
    if not t_stems:
        return []
    need = max(1, math.ceil(len(t_stems) * 0.6))
    hits: List[Sentence] = []
    topic_low = topic.lower()
    for s in an.sentences:
        found = sum(1 for ts in t_stems if has_word(s.stems, ts))
        sec_words = set(content_stems(s.section)) if s.section else set()
        sec_found = sum(1 for ts in t_stems if has_word(sec_words, ts))
        if found >= need or (sec_found >= need and found >= 1) or topic_low in s.text.lower():
            hits.append(s)
    # heading бойынша бөлімдегі барлық сөйлемдер де қатысты
    sec_hit = {s.section for s in hits if s.section and sum(1 for ts in t_stems if has_word(set(content_stems(s.section)), ts)) >= need}
    if sec_hit:
        have = {s.idx for s in hits}
        for s in an.sentences:
            if s.section in sec_hit and s.idx not in have:
                hits.append(s)
    hits.sort(key=lambda s: s.idx)
    return hits


def topic_in_material(an: Analysis, topic: str, min_sentences: int = 2) -> bool:
    topic = (topic or "").strip()
    if not topic:
        return True
    return len(find_topic_sentences(an, topic)) >= min_sentences


def contains_banned(text: str) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in BANNED_PATTERNS)


CITE_RE = re.compile(r"\[\d+(?:\s*[,–-]\s*\d+)*\]")


def normalize(text: str) -> str:
    text = CITE_RE.sub(" ", text)
    return re.sub(r"[^\w]+", " ", text.lower(), flags=re.U).strip()


def fragment_in_material(fragment: str, material: str) -> bool:
    """Дереккөз үзіндісі материалда бар ма (бос орын/тыныс белгілерін елемей, ~жуық)."""
    f = normalize(fragment)
    if len(f) < 12:
        return False
    m = normalize(material)
    if f in m:
        return True
    words = f.split()
    if len(words) < 4:
        return False
    # бастапқы және соңғы 4 сөз материалда бар болса — қабылдаймыз (қысқартылған үзінді)
    head, tail = " ".join(words[:4]), " ".join(words[-4:])
    return head in m and tail in m
