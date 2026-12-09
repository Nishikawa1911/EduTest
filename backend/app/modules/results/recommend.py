"""Нәтижеге қарай ұсыныс (kk/ru/en). Әлсіз тақырыптар сұрақтардың topic өрісінен алынады."""
from __future__ import annotations

from typing import List

REC = {
    "kk": {
        "high": "Сіз «{title}» тақырыбын өте жақсы меңгердіңіз ({p}%). Біліміңізді бекіту үшін күрделі деңгейдегі тестті тапсырып көріңіз.",
        "mid": "Жақсы нәтиже ({p}%). Қате жіберілген {w} сұрақ бойынша материалдың тиісті үзінділерін қайталап шығыңыз.",
        "low": "Нәтиже {p}%. Материалдың негізгі терминдері мен анықтамаларын мұқият оқып, тестті қайта тапсыруды ұсынамыз.",
        "weak": " Қайталауға ұсынылатын тақырыптар: {topics}.",
    },
    "ru": {
        "high": "Вы отлично освоили тему «{title}» ({p}%). Для закрепления попробуйте тест повышенной сложности.",
        "mid": "Хороший результат ({p}%). Повторите соответствующие фрагменты материала по {w} вопросам, в которых допущены ошибки.",
        "low": "Результат {p}%. Рекомендуем внимательно изучить основные термины и определения материала и пройти тест повторно.",
        "weak": " Темы для повторения: {topics}.",
    },
    "en": {
        "high": "You have mastered “{title}” very well ({p}%). Try a harder test to consolidate your knowledge.",
        "mid": "Good result ({p}%). Review the relevant parts of the material for the {w} questions you missed.",
        "low": "Result: {p}%. We recommend carefully studying the key terms and definitions of the material and retaking the test.",
        "weak": " Topics to review: {topics}.",
    },
}


def build_recommendation(lang: str, title: str, percent: float, wrong: int, weak_topics: List[str]) -> str:
    t = REC.get(lang, REC["kk"])
    p = f"{percent:g}"
    key = "high" if percent >= 85 else "mid" if percent >= 60 else "low"
    text = t[key].format(title=title, p=p, w=wrong)
    if weak_topics and key != "high":
        text += t["weak"].format(topics=", ".join(weak_topics[:3]))
    return text
