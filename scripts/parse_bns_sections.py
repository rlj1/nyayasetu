
from pathlib import Path
import re
import json

ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = ROOT / "data/processed/bns/bns_full_text.txt"
OUTPUT_PATH = ROOT / "data/processed/bns/bns_sections.json"

text = INPUT_PATH.read_text(encoding="utf-8")

# Start from actual legal provisions
start = text.rfind("Chapters and Sections")
legal_text = text[start:]

# Detect section starts
pattern = r"(?m)^[ \t]*(\d{1,3})\.(?=[ \t]|\()"
matches = list(re.finditer(pattern, legal_text))

sections = []

for index, match in enumerate(matches):
    section_number = int(match.group(1))

    section_start = match.start()

    if index + 1 < len(matches):
        section_end = matches[index + 1].start()
    else:
        section_end = len(legal_text)

    section_text = legal_text[section_start:section_end].strip()

    # Find the heading immediately before the section number
    preceding_text = legal_text[:section_start]

    previous_lines = [
        line.strip()
        for line in preceding_text.splitlines()
        if line.strip()
    ]

    heading = previous_lines[-1] if previous_lines else ""

    sections.append({
        "section_number": section_number,
        "section_heading": heading,
        "section_text": section_text
    })

# Save JSON
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH.write_text(
    json.dumps(sections, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("Sections extracted:", len(sections))
print("Output saved to:", OUTPUT_PATH)

print("\nFirst 3 sections:")

for section in sections[:3]:
    print(
        section["section_number"],
        "->",
        section["section_heading"]
    )

print("\nLast section:")
print(
    sections[-1]["section_number"],
    "->",
    sections[-1]["section_heading"]
)
