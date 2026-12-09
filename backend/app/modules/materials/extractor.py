import os
import re
from docx import Document
from pptx import Presentation


def clean_text(text: str) -> str:
    """Артық бос орындар мен бос жолдарды тазалайды."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _reflow(lines: list[str]) -> str:
    """PDF-тегі қатаң жол үзілістерін абзацқа біріктіреді және сөз тасымалын (дефис) қалпына келтіреді."""
    out: list[str] = []
    for ln in lines:
        ln = ln.strip()
        if not ln:
            out.append("")
            continue
        if out and out[-1]:
            prev = out[-1]
            if prev.endswith("-") and ln[:1].islower() and len(prev) > 3 and prev[-2].isalpha():
                out[-1] = prev[:-1] + ln
                continue
            if prev[-1] not in ".!?:;…»”)" and (ln[:1].islower() or len(prev) > 70):
                out[-1] = prev + " " + ln
                continue
        out.append(ln)
    return "\n".join(out)


def _strip_headers_footers(pages: list[list[str]]) -> list[list[str]]:
    """Көп бетте қайталанатын жолдарды (колонтитул) және жалаң бет нөмірлерін алып тастайды."""
    if len(pages) >= 3:
        cnt: dict[str, int] = {}
        for pg in pages:
            for ln in {x.strip() for x in pg[:3] + pg[-3:] if x.strip()}:
                cnt[ln] = cnt.get(ln, 0) + 1
        repeated = {ln for ln, c in cnt.items() if c >= max(3, int(len(pages) * 0.4))}
    else:
        repeated = set()
    cleaned = []
    for pg in pages:
        cleaned.append([ln for ln in pg if ln.strip() not in repeated and not re.fullmatch(r"\s*[-–]?\s*\d{1,4}\s*[-–]?\s*", ln)])
    return cleaned


def extract_text_from_file(file_path: str, file_type: str) -> str:
    """PDF, DOCX, PPTX немесе TXT файлынан мәтіндік мазмұнды шығарады."""
    ftype = file_type.upper()

    if ftype == "PDF":
        try:
            import fitz  # PyMuPDF
        except ImportError as exc:
            raise RuntimeError("PyMuPDF (fitz) кітапханасы орнатылмаған.") from exc

        raw_pages: list[list[str]] = []
        with fitz.open(file_path) as doc:
            for page in doc:
                raw_pages.append(page.get_text("text").splitlines())
        pages = _strip_headers_footers(raw_pages)
        pages_text = []
        for idx, lines in enumerate(pages, start=1):
            body = _reflow(lines).strip()
            if body:
                pages_text.append(f"[Бет {idx}]\n{body}")
        return clean_text("\n\n".join(pages_text))

    if ftype == "DOCX":
        doc = Document(file_path)
        parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return clean_text("\n".join(parts))

    if ftype == "PPTX":
        prs = Presentation(file_path)
        slides_text = []
        for idx, slide in enumerate(prs.slides, start=1):
            items = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    items.append(shape.text.strip())
            if items:
                slides_text.append(f"[Слайд {idx}]\n" + "\n".join(items))
        return clean_text("\n\n".join(slides_text))

    if ftype == "TXT":
        for encoding in ("utf-8", "utf-8-sig", "cp1251", "latin-1"):
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    return clean_text(f.read())
            except UnicodeDecodeError:
                continue
        raise ValueError("TXT файлының кодталуын оқу мүмкін болмады.")

    raise ValueError(f"Қолдау көрсетілмейтін файл форматы: {file_type}")


def segment_text(text: str, max_chars: int = 1800) -> list[str]:
    """Мәтінді 1500–2000 таңбалық мағыналық сегменттерге бөледі (2.6-бөлім)."""
    if not text:
        return []
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    segments: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 1 <= max_chars:
            current = f"{current}\n{para}".strip()
        else:
            if current:
                segments.append(current)
            if len(para) > max_chars:
                for i in range(0, len(para), max_chars):
                    segments.append(para[i : i + max_chars])
                current = ""
            else:
                current = para
    if current:
        segments.append(current)
    return segments
