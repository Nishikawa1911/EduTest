import io
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from app.schemas.schemas import TestResultDetail

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "fonts")
REGULAR_FONT = os.path.join(FONT_DIR, "DejaVuSans.ttf")
BOLD_FONT = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")


def _register_fonts() -> tuple[str, str]:
    if os.path.exists(REGULAR_FONT) and "DejaVuSans" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("DejaVuSans", REGULAR_FONT))
    if os.path.exists(BOLD_FONT) and "DejaVuSans-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", BOLD_FONT))
    if "DejaVuSans" in pdfmetrics.getRegisteredFontNames():
        return "DejaVuSans", "DejaVuSans-Bold"
    return "Helvetica", "Helvetica-Bold"


def _escape_html(text: str) -> str:
    return (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


LABELS = {
    "kk": {"title": "AI Quiz Generator — Тест нәтижесі бойынша есеп", "test": "Тест атауы", "user": "Пайдаланушы",
           "date": "Тапсырылған күні", "head": ["Жалпы балл", "Пайыздық нәтиже", "Дұрыс жауаптар", "Қате жауаптар", "Уақыт"],
           "rec": "AI ұсынысы", "analysis": "Сұрақтар бойынша толық талдау", "q": "{n}-сұрақ ({e}/{p} балл)",
           "ok": "✓ Дұрыс", "bad": "✕ Қате", "yours": "Сіздің жауабыңыз", "correct": "Дұрыс жауап",
           "expl": "Түсіндірме", "src": "Дереккөз", "none": "Жауап берілмеді", "topics": "Тақырыптар бойынша нәтиже"},
    "ru": {"title": "AI Quiz Generator — Отчёт о результатах теста", "test": "Название теста", "user": "Пользователь",
           "date": "Дата прохождения", "head": ["Общий балл", "Результат, %", "Верные ответы", "Ошибки", "Время"],
           "rec": "Рекомендация ИИ", "analysis": "Подробный разбор по вопросам", "q": "Вопрос {n} ({e}/{p} б.)",
           "ok": "✓ Верно", "bad": "✕ Неверно", "yours": "Ваш ответ", "correct": "Правильный ответ",
           "expl": "Пояснение", "src": "Источник", "none": "Ответ не дан", "topics": "Результаты по темам"},
    "en": {"title": "AI Quiz Generator — Test result report", "test": "Test title", "user": "User",
           "date": "Completed on", "head": ["Total score", "Percent", "Correct answers", "Wrong answers", "Time"],
           "rec": "AI recommendation", "analysis": "Detailed question analysis", "q": "Question {n} ({e}/{p} pts)",
           "ok": "✓ Correct", "bad": "✕ Wrong", "yours": "Your answer", "correct": "Correct answer",
           "expl": "Explanation", "src": "Source", "none": "No answer", "topics": "Results by topic"},
}


def build_result_pdf(user_name: str, user_email: str, detail: TestResultDetail, lang: str = "kk") -> bytes:
    """ReportLab көмегімен қазақ әріптерін толық қолдайтын PDF есеп жасайды."""
    L = LABELS.get(lang, LABELS["kk"])
    font_reg, font_bold = _register_fonts()
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"AI Quiz Generator - {detail.test_title}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "KazTitle",
        parent=styles["Heading1"],
        fontName=font_bold,
        fontSize=16,
        textColor=colors.HexColor("#252538"),
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "KazSub",
        parent=styles["Normal"],
        fontName=font_reg,
        fontSize=10,
        textColor=colors.HexColor("#64748B"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "KazH2",
        parent=styles["Heading2"],
        fontName=font_bold,
        fontSize=12,
        textColor=colors.HexColor("#8B7CF6"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "KazBody",
        parent=styles["Normal"],
        fontName=font_reg,
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#252538"),
    )
    bold_body = ParagraphStyle(
        "KazBodyBold",
        parent=body_style,
        fontName=font_bold,
    )

    story = []
    story.append(Paragraph(L["title"], title_style))
    story.append(
        Paragraph(
            f"{L['test']}: <b>{_escape_html(detail.test_title)}</b><br/>"
            f"{L['user']}: {_escape_html(user_name)} ({_escape_html(user_email)})<br/>"
            f"{L['date']}: {detail.finished_at.strftime('%d.%m.%Y %H:%M')}",
            sub_style,
        )
    )

    mins = detail.duration_sec // 60
    secs = detail.duration_sec % 60
    summary_data = [
        L["head"],
        [
            f"{detail.score} / {detail.max_score}",
            f"{detail.percent:.1f}%",
            f"{detail.correct_count}",
            f"{detail.wrong_count}",
            f"{mins:02d}:{secs:02d}",
        ],
    ]
    summary_table = Table(summary_data, colWidths=[34 * mm, 36 * mm, 34 * mm, 34 * mm, 34 * mm])
    summary_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), font_bold),
                ("FONTNAME", (0, 1), (-1, 1), font_bold),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F1FE")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#252538")),
                ("TEXTCOLOR", (1, 1), (1, 1), colors.HexColor("#8B7CF6")),
                ("TEXTCOLOR", (2, 1), (2, 1), colors.HexColor("#10B981")),
                ("TEXTCOLOR", (3, 1), (3, 1), colors.HexColor("#EF4444")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E2E8F0")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 10))

    if detail.ai_recommendation:
        story.append(Paragraph(L["rec"], h2_style))
        story.append(Paragraph(_escape_html(detail.ai_recommendation), body_style))
        story.append(Spacer(1, 8))

    if detail.topic_stats:
        story.append(Paragraph(L["topics"], h2_style))
        rows = [[_escape_html(t.topic), f"{t.correct}/{t.total}"] for t in detail.topic_stats]
        tt = Table([[Paragraph(r[0], body_style), r[1]] for r in rows], colWidths=[130 * mm, 30 * mm])
        tt.setStyle(TableStyle([("FONTNAME", (1, 0), (1, -1), font_bold), ("FONTSIZE", (1, 0), (1, -1), 9.5),
                                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                                ("ALIGN", (1, 0), (1, -1), "CENTER")]))
        story.append(tt)
        story.append(Spacer(1, 8))

    story.append(Paragraph(L["analysis"], h2_style))

    for q in detail.question_details:
        status_label = L["ok"] if q.is_correct else L["bad"]
        status_color = "#10B981" if q.is_correct else "#EF4444"
        story.append(
            Paragraph(
                f"<b>{L['q'].format(n=q.order_no, e=q.earned_points, p=q.points)} — "
                f"<font color='{status_color}'>{status_label}</font></b>",
                bold_body,
            )
        )
        story.append(Paragraph(_escape_html(q.question_text), body_style))
        story.append(Paragraph(f"<b>{L['yours']}:</b> {_escape_html(q.user_answer_text or L['none'])}", body_style))
        story.append(Paragraph(f"<b>{L['correct']}:</b> {_escape_html(q.correct_answer_text)}", body_style))
        if q.explanation:
            story.append(Paragraph(f"<b>{L['expl']}:</b> {_escape_html(q.explanation)}", body_style))
        if q.source_fragment:
            page = f" ({q.source_page})" if q.source_page else ""
            story.append(Paragraph(f"<b>{L['src']}{page}:</b> {_escape_html(q.source_fragment[:300])}", body_style))
        story.append(Spacer(1, 7))

    doc.build(story)
    return buffer.getvalue()
