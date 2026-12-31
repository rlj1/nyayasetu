from pathlib import Path
import json
import re

from pypdf import PdfReader


# --------------------------------------------------
# PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

PDF_PATH = ROOT / "data/raw/bns/BNS_2023_Official.pdf"
OUTPUT_DIR = ROOT / "data/processed/bns"

TEXT_PATH = OUTPUT_DIR / "bns_full_text.txt"
TOC_PATH = OUTPUT_DIR / "bns_toc_headings.json"
SECTIONS_PATH = OUTPUT_DIR / "bns_sections.json"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 1. EXTRACT PDF TEXT
# --------------------------------------------------

def extract_pdf_text():
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"PDF not found: {PDF_PATH}")

    reader = PdfReader(PDF_PATH)

    pages = [
        page.extract_text() or ""
        for page in reader.pages
    ]

    text = "\n".join(pages)

    TEXT_PATH.write_text(text, encoding="utf-8")

    print("PDF pages:", len(pages))
    print("Extracted characters:", len(text))

    return text


# --------------------------------------------------
# 2. EXTRACT OFFICIAL TOC HEADINGS
# --------------------------------------------------

def extract_toc(text):
    start = text.find("CHAPTER I")
    end = text.find("CORRESPONDING SECTION TABLE OF BNS")

    if start == -1 or end == -1 or end <= start:
        raise ValueError("Could not locate the BNS table of contents.")

    toc_text = text[start:end]

    toc_text = toc_text.split(
        "Note: For Reference only.", 1
    )[0]

    pattern = r"(?m)^[ \t]*(\d{1,3})\.[ \t]+([^\n]+)"
    matches = list(re.finditer(pattern, toc_text))

    headings = []

    for index, match in enumerate(matches):
        number = int(match.group(1))
        heading = match.group(2).strip()

        next_start = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(toc_text)
        )

        continuation = toc_text[match.end():next_start]

        continuation = re.split(
            r"(?m)^[ \t]*(?:CHAPTER\s+[IVX]+|Of\s+)",
            continuation,
            maxsplit=1
        )[0]

        extra_lines = [
            line.strip()
            for line in continuation.splitlines()
            if line.strip()
        ]

        heading += " " + " ".join(extra_lines)
        heading = re.sub(r"\s+", " ", heading).strip()

        headings.append({
            "section_number": number,
            "section_heading": heading
        })

    numbers = [item["section_number"] for item in headings]

    if len(headings) != 358 or set(numbers) != set(range(1, 359)):
        raise ValueError(
            f"TOC validation failed. Found {len(headings)} headings."
        )

    TOC_PATH.write_text(
        json.dumps(headings, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Official headings extracted:", len(headings))

    return {
        item["section_number"]: item["section_heading"]
        for item in headings
    }


# --------------------------------------------------
# 3. PARSE LEGAL SECTIONS
# --------------------------------------------------

def parse_sections(text, official_headings):
    marker = "CHAPTER I"
    start = text.find(marker)

    if start == -1:
        raise ValueError("Could not locate the beginning of BNS chapters.")

    # Exclude the TOC and begin from the main chapter text.
    main_text = text[start:]

    # Find section-number markers, including formats like 115.(1).
    pattern = r"(?m)^[ \t]*(\d{1,3})\.(?=[ \t]|\()"

    matches = [
        match
        for match in re.finditer(pattern, main_text)
        if int(match.group(1)) in official_headings
    ]

    sections = []

    for index, match in enumerate(matches):
        number = int(match.group(1))

        # Only retain the first occurrence of each section number.
        if any(item["section_number"] == number for item in sections):
            continue

        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(main_text)
        )

        section_text = main_text[match.start():end].strip()

        sections.append({
            "section_number": number,
            "section_heading": official_headings[number],
            "section_text": section_text
        })

    sections.sort(key=lambda item: item["section_number"])

    if len(sections) != 358:
        raise ValueError(
            f"Section parsing failed. Found {len(sections)} sections."
        )

    # Validate section numbering.
    actual_numbers = [
        item["section_number"] for item in sections
    ]

    if actual_numbers != list(range(1, 359)):
        raise ValueError("Section numbering is incomplete or unordered.")

    print("Sections parsed:", len(sections))

    return sections


# --------------------------------------------------
# 4. CLEAN SECTION BOUNDARIES
# --------------------------------------------------


def clean_section_boundaries(sections):
    cleaned = []
    audit = []

    for section in sections:
        original = section["section_text"]
        lines = original.splitlines()

        # Find non-empty lines near the end of the section.
        nonempty_positions = [
            i for i, line in enumerate(lines)
            if line.strip()
        ]

        tail_positions = nonempty_positions[-12:]

        structural_patterns = [
            r"^CHAPTER\s+[IVX]+\s*$",
            r"^Of\s+",
            r"^Bharatiya Nyaya Sanhita,",
            r"^Indian Penal Code,",
            r"^Note:\s*For Reference only\.",
            r"^HomePage$",
        ]

        cutoff = None

        for position in tail_positions:
            line = lines[position].strip()

            if any(
                re.match(pattern, line)
                for pattern in structural_patterns
            ):
                cutoff = position
                break

        if cutoff is not None:
            content = "\n".join(lines[:cutoff]).strip()

            removed_lines = [
                line.strip()
                for line in lines[cutoff:]
                if line.strip()
            ]
        else:
            content = original.strip()
            removed_lines = []

        cleaned.append({
            **section,
            "section_text": content
        })

        if removed_lines:
            audit.append({
                "section_number": section["section_number"],
                "original_characters": len(original),
                "cleaned_characters": len(content),
                "removed_lines": removed_lines
            })

    print("Sections cleaned:", len(cleaned))
    print("Boundary modifications:", len(audit))

    return cleaned, audit

# --------------------------------------------------
# 5. SAVE OUTPUTS
# --------------------------------------------------

def main():
    print("\nBNS DOCUMENT PREPARATION")
    print("=" * 40)

    text = extract_pdf_text()

    headings = extract_toc(text)

    sections = parse_sections(text, headings)

    sections, audit = clean_section_boundaries(sections)

    SECTIONS_PATH.write_text(
        json.dumps(sections, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    audit_path = OUTPUT_DIR / "bns_boundary_cleanup_audit.json"

    audit_path.write_text(
        json.dumps(audit, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\nPREPARATION COMPLETE")
    print("Sections:", len(sections))
    print("TOC headings:", len(headings))
    print("Audit records:", len(audit))


if __name__ == "__main__":
    main()