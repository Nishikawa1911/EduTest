"""Тестті оқуға ыңғайлы Word (.docx) құжатына айналдыру: басып шығаруға немесе жіберуге арналған."""
import io
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from app.models.models import Test

LETTERS = {
    "kk": "АӘБВГДЕЖЗИКЛ",
    "ru": "АБВГДЕЖЗИКЛМ",
    "en": "ABCDEFGHIJKL",
}

LABELS = {
    "kk": {
        "topic": "Тақырып", "difficulty": "Қиындық", "questions": "Сұрақ саны", "time": "Уақыт", "min": "мин",
        "diff": {"easy": "Жеңіл", "medium": "Орташа", "hard": "Күрделі"},
        "student": "Аты-жөні: ______________________   Тобы: __________   Күні: __________",
        "points": "балл",
        "types": {"single": "бір дұрыс жауап", "multiple": "бірнеше дұрыс жауап", "true_false": "ақиқат / жалған", "open": "ашық сұрақ"},
        "open_hint": "Жауабы:",
        "key": "Жауап кілті", "no": "№", "answer": "Дұрыс жауап", "explanation": "Түсініктеме",
    },
    "ru": {
        "topic": "Тема", "difficulty": "Сложность", "questions": "Вопросов", "time": "Время", "min": "мин",
        "diff": {"easy": "Лёгкий", "medium": "Средний", "hard": "Сложный"},
        "student": "ФИО: ______________________   Группа: __________   Дата: __________",
        "points": "балл.",
        "types": {"single": "один правильный ответ", "multiple": "несколько правильных ответов", "true_false": "верно / неверно", "open": "открытый вопрос"},
        "open_hint": "Ответ:",
        "key": "Ключ ответов", "no": "№", "answer": "Правильный ответ", "explanation": "Пояснение",
    },
    "en": {
        "topic": "Topic", "difficulty": "Difficulty", "questions": "Questions", "time": "Time", "min": "min",
        "diff": {"easy": "Easy", "medium": "Medium", "hard": "Hard"},
        "student": "Name: ______________________   Group: __________   Date: __________",
        "points": "pt",
        "types": {"single": "one correct answer", "multiple": "several correct answers", "true_false": "true / false", "open": "open question"},
        "open_hint": "Answer:",
        "key": "Answer key", "no": "#", "answer": "Correct answer", "explanation": "Explanation",
    },
}

MUTED = RGBColor(0x6E, 0x6E, 0x85)


def build_test_docx(test: Test, ui_lang: str, with_answers: bool) -> bytes:
    L = LABELS.get(ui_lang, LABELS["kk"])
    letters = LETTERS.get(test.language, LETTERS["kk"])

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    for section in doc.sections:
        section.left_margin = section.right_margin = Pt(56)
        section.top_margin = section.bottom_margin = Pt(48)

    title = doc.add_heading(test.title, level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = []
    if test.topic and test.topic.strip() and test.topic.strip() != test.title.strip():
        meta.append(f"{L['topic']}: {test.topic}")
    meta.append(f"{L['difficulty']}: {L['diff'].get(test.difficulty, test.difficulty)}")
    meta.append(f"{L['questions']}: {len(test.questions)}")
    meta.append(f"{L['time']}: {test.time_limit_min} {L['min']}")
    p = doc.add_paragraph(" • ".join(meta))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs:
        r.font.color.rgb = MUTED
        r.font.size = Pt(10.5)

    doc.add_paragraph(L["student"]).paragraph_format.space_after = Pt(14)

    for n, q in enumerate(test.questions, start=1):
        qp = doc.add_paragraph()
        qp.paragraph_format.space_before = Pt(10)
        qp.paragraph_format.space_after = Pt(4)
        qp.paragraph_format.keep_with_next = True
        run = qp.add_run(f"{n}. {q.question_text}")
        run.bold = True
        hint = qp.add_run(f"  ({L['types'].get(q.question_type, q.question_type)}; {q.points} {L['points']})")
        hint.italic = True
        hint.font.size = Pt(10)
        hint.font.color.rgb = MUTED

        if q.question_type == "open":
            doc.add_paragraph(f"{L['open_hint']} " + "_" * 60)
            doc.add_paragraph("_" * 70)
            continue
        mark = "☐" if q.question_type == "multiple" else "○"
        for i, a in enumerate(q.answers):
            letter = letters[i] if i < len(letters) else str(i + 1)
            ap = doc.add_paragraph(f"{mark}  {letter}) {a.answer_text}")
            ap.paragraph_format.left_indent = Pt(18)
            ap.paragraph_format.space_after = Pt(1)

    if with_answers:
        doc.add_page_break()
        doc.add_heading(L["key"], level=2)
        has_expl = any((q.explanation or "").strip() for q in test.questions)
        cols = 3 if has_expl else 2
        table = doc.add_table(rows=1, cols=cols)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        for cell, text in zip(hdr, [L["no"], L["answer"], L["explanation"]][:cols]):
            cell.text = ""
            cell.paragraphs[0].add_run(text).bold = True
        for n, q in enumerate(test.questions, start=1):
            if q.question_type == "open":
                answer = "; ".join(a.answer_text for a in q.answers if a.is_correct)
            else:
                parts = []
                for i, a in enumerate(q.answers):
                    if a.is_correct:
                        letter = letters[i] if i < len(letters) else str(i + 1)
                        parts.append(f"{letter}) {a.answer_text}")
                answer = ", ".join(parts)
            row = table.add_row().cells
            row[0].text = str(n)
            row[1].text = answer or "—"
            if has_expl:
                row[2].text = (q.explanation or "").strip()

        widths = [Cm(1.2), Cm(7.5), Cm(8.0)] if has_expl else [Cm(1.2), Cm(15.5)]
        table.autofit = False
        for row in table.rows:
            for cell, w in zip(row.cells, widths):
                cell.width = w

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
