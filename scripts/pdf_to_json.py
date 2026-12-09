"""Extract a draft SciAudit paper JSON from a PDF with a text layer."""

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    sys.exit("Install pdfplumber first: python -m pip install pdfplumber")


CAPTION = re.compile(
    r"^(?P<label>(?:Table|Figure|Fig\.|Таблица|Рисунок|Рис\.)\s+[A-ZА-Я]?\d+(?:\.\d+)*)"
    r"(?=\s*[:.]|\s*$)",
    re.IGNORECASE,
)
NUMBERED_HEADING = re.compile(r"^[1-9]\d?(?:\.\d+)*\s+[^\W\d_][^:;.!?]{0,80}(?<!-)$")
NAMED_HEADINGS = {
    "abstract", "introduction", "methods", "results", "discussion", "limitations",
    "conclusion", "conclusions", "references", "аннотация", "введение",
    "методы", "результаты", "обсуждение", "литература",
}


def inside(box, region):
    x0, top, x1, bottom = box
    left, start, right, end = region
    tolerance = 0.5
    return (
        x0 >= left - tolerance and top >= start - tolerance
        and x1 <= right + tolerance and bottom <= end + tolerance
    )


def page_tables(page, textboxes):
    captions = []
    for box in textboxes:
        match = CAPTION.match(box.get("text", "").strip().split("\n", 1)[0])
        if match:
            captions.append((box, match.group("label")))
    tables = []
    for table in page.find_tables():
        left, top, right, bottom = table.bbox
        nearby = []
        for box, label in captions:
            if box["x0"] < right and box["x1"] > left:
                distance = max(top - box["bottom"], box["top"] - bottom, 0)
                if distance <= 72:
                    nearby.append((distance, label))
        label = min(nearby)[1] if nearby else None
        if label and not label.casefold().startswith(("table", "таблица")):
            continue
        rows = table.extract()
        if len(rows) < 2 or not rows[0] or len(rows[0]) < 2:
            continue
        cells = [
            " | ".join(" ".join((cell or "").split()) for cell in row)
            for row in rows
            if any(cell and cell.strip() for cell in row)
        ]
        if len(cells) >= 2:
            block = {"kind": "table", "text": "\n".join(cells)}
            if label:
                block["label"] = label
            tables.append((table.bbox, block))
    return tables


def classify(text):
    first, _, rest = text.partition("\n")
    first = first.strip()
    caption = CAPTION.match(first)
    if caption:
        yield {"kind": "caption", "label": caption.group("label"), "text": text}
    elif first.casefold() in NAMED_HEADINGS or NUMBERED_HEADING.fullmatch(first):
        yield {"kind": "heading", "text": first}
        if rest.strip():
            yield {"kind": "text", "text": rest.strip()}
    else:
        yield {"kind": "text", "text": text}


def extract_page(page):
    textboxes = page.objects.get("textboxhorizontal", [])
    tables = page_tables(page, textboxes)
    pending = list(tables)
    for box in textboxes:
        text = box.get("text", "").strip()
        if not text:
            continue
        bounds = (box["x0"], box["top"], box["x1"], box["bottom"])
        covered = next((table for table in tables if inside(bounds, table[0])), None)
        if covered is None:
            yield from classify(text)
        elif covered in pending:
            pending.remove(covered)
            yield covered[1]

    if not any(box.get("text", "").strip() for box in textboxes):
        text = (page.extract_text(layout=True) or "").strip()
        if text:
            yield {"kind": "text", "text": text}

    for _, block in pending:
        yield block


def extract_paper(pdf_path, paper_id, title):
    blocks, empty_pages = [], []
    section = None
    with pdfplumber.open(pdf_path, laparams={"all_texts": True, "boxes_flow": 0.5}) as document:
        for page in document.pages:
            previous_size = len(blocks)
            for block in extract_page(page):
                if block["kind"] == "heading":
                    section = block["text"]
                if section is not None:
                    block["section"] = section
                block["page"] = page.page_number
                block["bid"] = f"b{len(blocks) + 1:03}"
                blocks.append(block)
            if len(blocks) == previous_size:
                empty_pages.append(page.page_number)
            page.close()
    return {"paper_id": paper_id, "title": title, "blocks": blocks}, empty_pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--paper-id", required=True, help="For example P016, P062 or P068.")
    parser.add_argument("--title", required=True, help="Publication title as listed in the sources.")
    parser.add_argument("--output", type=Path, help="Defaults to <paper-id>.json in this folder.")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.paper_id):
        parser.error("--paper-id must contain only letters, digits, underscores or hyphens")
    if not args.title.strip():
        parser.error("--title must not be empty")
    destination = args.output or Path(args.paper_id + ".json")
    if destination.exists():
        parser.error(f"{destination} already exists. Choose a new filename.")
    try:
        paper, empty_pages = extract_paper(args.pdf, args.paper_id, args.title.strip())
        if not paper["blocks"]:
            parser.exit(1, "No text was extracted. Run OCR on scanned pages first.\n")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8", newline="\n") as output:
            json.dump(paper, output, ensure_ascii=False, indent=2)
            output.write("\n")
    except (OSError, ValueError, pdfplumber.utils.exceptions.PdfminerException) as error:
        parser.exit(1, f"Could not convert the PDF: {error}\n")

    if empty_pages:
        pages = ", ".join(map(str, empty_pages))
        print(f"No text or tables found on PDF pages: {pages}. Inspect these pages.", file=sys.stderr)
    table_count = sum(block["kind"] == "table" for block in paper["blocks"])
    print(f"{destination}: {len(paper['blocks'])} blocks, {table_count} detected tables.")
    print("Check the draft against the PDF, especially tables, captions and section boundaries.")


if __name__ == "__main__":
    main()
