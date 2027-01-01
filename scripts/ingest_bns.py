"""
Parse the official Bharatiya Nyaya Sanhita PDF into section-aware JSON chunks.
"""

import json
import re
import sys
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.config import CHUNKS_PATH as OUTPUT_PATH, PDF_PATH


# --------------------------------------------------
# Paths and configuration
# --------------------------------------------------

START_PAGE = 74
MAX_CHARS = 3000
TOP_CROP = 0.06
BOTTOM_CROP = 0.06


# --------------------------------------------------
# Patterns
# --------------------------------------------------

SECTION = re.compile(r"^(\d{1,3})\s*\.\s*")

CHAPTER = re.compile(r"^CHAPTER\s+[IVXLC]+\b", re.I)

NEW_PARA = re.compile(
    r"^(\(\w{1,5}\)|Explanation|Illustration|Exception|Provided)"
)

# A new paragraph may only follow a line that ends like this.
PARA_END = re.compile(r"([.;:,—–-]|\bor|\band|Illustrations?)[\"”’]?$")

NOISE = re.compile(
    r"^((Chapters and Sections )?HomePage|"
    r"Note: For Reference only\.|[—_ ]{3,})$",
    re.I
)

BOLD = re.compile(r"bold|black|heavy|-bd\b|,b\b", re.I)

ITALIC = re.compile(r"italic|oblique", re.I)


# --------------------------------------------------
# Step 1: Extract lines with font information
# --------------------------------------------------

def read_lines(pdf_path, start_page, top, bottom):

    with pdfplumber.open(pdf_path) as pdf:

        for page_number, page in enumerate(
            pdf.pages[start_page - 1:],
            start_page
        ):

            area = page.crop((
                0,
                page.height * top,
                page.width,
                page.height * (1 - bottom)
            ))

            for line in area.extract_text_lines(return_chars=True):

                text = re.sub(r"\s+", " ", line["text"]).strip()

                chars = [
                    char
                    for char in line["chars"]
                    if char["text"].strip()
                ]

                if (
                    not text
                    or not chars
                    or re.fullmatch(r"\d+", text)
                    or NOISE.match(text)
                ):
                    continue

                font_names = [
                    char["fontname"] for char in chars
                ]

                yield {
                    "text": text,
                    "page": page_number,
                    "font": font_names[0],
                    "bold": bool(BOLD.search(font_names[0])),
                    "italic": all(
                        ITALIC.search(font)
                        for font in font_names
                    )
                }


# --------------------------------------------------
# Step 2: Extract section titles
# --------------------------------------------------

def is_caps(text):

    return (
        any(char.isalpha() for char in text)
        and text == text.upper()
    )


def pop_title(buffer):
    """
    The section title appears immediately before
    the bold section number. It may span multiple lines.
    """

    if not buffer:
        return ""

    title = [buffer.pop()["text"]]

    while (
        buffer
        and len(title) < 3
        and not buffer[-1]["text"].endswith(
            (".", "—", ":", ";", '."', ".”")
        )
    ):
        title.insert(0, buffer.pop()["text"])

    return " ".join(title).replace("- ", "-").rstrip(". ")


# --------------------------------------------------
# Step 3: Identify sections
# --------------------------------------------------

def parse(lines):

    sections = []
    buffer = []
    current = None
    in_heading = False

    for line in lines:

        text = line["text"]

        # Ignore chapter headings.
        if CHAPTER.match(text):
            in_heading = True
            continue

        if in_heading and is_caps(text):
            continue

        in_heading = False

        # Ignore bold-italic subheadings.
        if (
            line["italic"] and line["bold"]
        ) or text == "Of sexual offences":
            continue

        match = SECTION.match(text)

        section_number = (
            int(match.group(1))
            if match and line["bold"]
            else None
        )

        # A bold numbered heading indicates a new section.
        if section_number is not None:

            if not 1 <= section_number <= 358:
                buffer.append(line)
                continue

            if current is not None:
                if section_number <= current["section"]:
                    buffer.append(line)
                    continue

                if section_number != current["section"] + 1:
                    print(
                        f"WARNING: Gap between sections "
                        f"{current['section']} and {section_number}",
                        file=sys.stderr
                    )

            title = pop_title(buffer)

            if current is not None:
                current["lines"] = buffer

            current = {
                "section": section_number,
                "title": title,
                "page": line["page"]
            }

            sections.append(current)

            # Keep the remaining text after the section number.
            remaining_text = text[match.end():].strip()

            buffer = (
                [{**line, "text": remaining_text}]
                if remaining_text
                else []
            )

        else:
            buffer.append(line)

    # Attach remaining lines to the final section.
    if current is not None:
        current["lines"] = buffer

    return sections


# --------------------------------------------------
# Step 4: Combine lines into paragraphs
# --------------------------------------------------

def paragraphs(lines):

    result = []

    for line in lines:

        text = line["text"]

        if not text:
            continue

        if not result or (
            NEW_PARA.match(text)
            and (
                PARA_END.search(result[-1])
                or re.match(r"\(\w{1,5}\) [A-Z]", text)
            )
        ):
            result.append(text)

        else:
            separator = (
                "" if result[-1].endswith("-") else " "
            )

            result[-1] += separator + text

    return result


# --------------------------------------------------
# Step 5: Create section-aware chunks
# --------------------------------------------------

def to_chunks(sections, max_chars):

    chunks = []

    for section in sections:

        section_paragraphs = paragraphs(section["lines"])

        parts = [""]
        
        for paragraph in section_paragraphs:

            if (
                parts[-1]
                and len(parts[-1]) + len(paragraph) > max_chars
            ):
                parts.append("")

            parts[-1] += (
                "\n" if parts[-1] else ""
            ) + paragraph

        for part_number, part in enumerate(parts, start=1):

            if not part.strip():
                continue

            chunks.append({
                "chunk_id": (
                    f"bns_{section['section']}_{part_number}"
                ),
                "section": section["section"],
                "title": section["title"],
                "page": section["page"],
                "text": part.strip()
            })

    return chunks


# --------------------------------------------------
# Step 6: Save and validate output
# --------------------------------------------------

def main():

    print("Reading BNS PDF...")
    print(f"Input: {PDF_PATH}")

    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"PDF not found: {PDF_PATH}"
        )

    lines = list(
        read_lines(
            PDF_PATH,
            START_PAGE,
            TOP_CROP,
            BOTTOM_CROP
        )
    )

    print(f"Extracted lines: {len(lines)}")

    sections = parse(lines)

    section_numbers = [
        section["section"]
        for section in sections
    ]

    expected = set(range(1, 359))
    found = set(section_numbers)

    missing = sorted(expected - found)

    duplicates = sorted({
        number
        for number in section_numbers
        if section_numbers.count(number) > 1
    })

    if missing or duplicates:
        raise SystemExit(
            f"Bad parse. Missing: {missing}, duplicates: {duplicates}"
        )

    chunks = to_chunks(sections, MAX_CHARS)

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chunks,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\n========== EXTRACTION REPORT ==========")

    print(f"Sections identified: {len(sections)}")
    print(f"Unique section numbers: {len(found)}")
    print(f"Missing sections: {missing}")
    print(f"Duplicate sections: {duplicates}")
    print(f"Total chunks: {len(chunks)}")

    print(f"\nOutput saved to:\n{OUTPUT_PATH}")

    print("\n========== FIRST 3 SECTIONS ==========")

    for section in sections[:3]:

        print(f"\nSection {section['section']}")
        print(f"Title: {section['title']}")
        print(f"PDF page: {section['page']}")
        print(
            "\n".join(
                paragraphs(section["lines"])
            )[:500]
        )


if __name__ == "__main__":
    main()