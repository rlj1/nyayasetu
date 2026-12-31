from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = ROOT / "data/processed/bns/bns_sections.json"

sections = json.loads(
    INPUT_PATH.read_text(encoding="utf-8")
)

empty_headings = []
empty_texts = []
short_sections = []

for section in sections:
    number = section["section_number"]

    if not section["section_heading"].strip():
        empty_headings.append(number)

    if not section["section_text"].strip():
        empty_texts.append(number)

    if len(section["section_text"].strip()) < 100:
        short_sections.append(number)

numbers = [
    section["section_number"]
    for section in sections
]

print("Total sections:", len(sections))
print("Unique section numbers:", len(set(numbers)))
print("Empty headings:", empty_headings)
print("Empty texts:", empty_texts)
print("Suspiciously short sections:", short_sections)
print("Missing numbers:", sorted(set(range(1, 359)) - set(numbers)))

if (
    len(sections) == 358
    and len(set(numbers)) == 358
    and not empty_headings
    and not empty_texts
    and not short_sections
):
    print("\nDATA QUALITY CHECK PASSED")
else:
    print("\nDATA QUALITY CHECK NEEDS REVIEW")