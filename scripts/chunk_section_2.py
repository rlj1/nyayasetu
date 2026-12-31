
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = ROOT / "data/processed/bns/bns_sections.json"
OUTPUT_PATH = ROOT / "data/processed/bns/section_2_chunks.jsonl"

MAX_CHARS = 1200

sections = json.loads(
    INPUT_PATH.read_text(encoding="utf-8")
)

section = next(
    item for item in sections
    if item["section_number"] == 2
)

text = section["section_text"]

# --------------------------------------------------
# 1. Detect the 39 sequential definitions
# --------------------------------------------------

matches = list(
    re.finditer(r"(?m)^[ \t]*\((\d+)\)", text)
)

definitions = []
expected = 1

for match in matches:
    number = int(match.group(1))

    if number == expected:
        definitions.append({
            "number": number,
            "start": match.start()
        })
        expected += 1

if expected != 40:
    raise ValueError(
        f"Expected 39 definitions, found {expected - 1}"
    )

intro = text[:definitions[0]["start"]].strip()

units = []

for index, definition in enumerate(definitions):
    start = definition["start"]

    end = (
        definitions[index + 1]["start"]
        if index + 1 < len(definitions)
        else len(text)
    )

    units.append({
        "number": definition["number"],
        "text": text[start:end].strip()
    })


# --------------------------------------------------
# 2. Common chunk creation function
# --------------------------------------------------

chunks = []

def add_chunk(numbers, chunk_text, part=None):

    if not chunk_text.strip():
        return

    if len(numbers) == 1:
        chunk_id = (
            f"bns_section_2_definition_{numbers[0]}"
        )
    else:
        chunk_id = (
            f"bns_section_2_definitions_"
            f"{numbers[0]}_{numbers[-1]}"
        )

    if part is not None:
        chunk_id += f"_part_{part}"

    chunks.append({
        "section_number": 2,
        "section_heading": "Definitions",
        "definition_numbers": numbers,
        "chunk_id": chunk_id,
        "chunk_text": chunk_text.strip()
    })


# --------------------------------------------------
# 3. Split long definition (28) by main clauses
# --------------------------------------------------

def split_definition_28(unit):

    definition_text = unit["text"]

    explanation_start = definition_text.find(
        "Explanation.—"
    )

    if explanation_start == -1:
        raise ValueError(
            "Explanation marker not found in definition 28."
        )

    main_text = definition_text[:explanation_start]

    # Locate clause (k).
    k_match = re.search(
        r"(?m)^[ \t]*\(k\)",
        main_text
    )

    if not k_match:
        raise ValueError("Main clause (k) not found.")

    # Find only main clauses (a) through (j).
    earlier_clauses = list(
        re.finditer(
            r"(?m)^[ \t]*\(([a-j])\)",
            main_text[:k_match.start()]
        )
    )

    # Add clause (k), including its nested (i) and (ii).
    clause_matches = earlier_clauses + [k_match]

    if len(clause_matches) != 11:
        raise ValueError(
            f"Expected 11 main clauses, found {len(clause_matches)}"
        )

    parent = main_text[:clause_matches[0].start()].strip()

    current_clauses = []
    current_length = 0
    part = 1

    for index, match in enumerate(clause_matches):

        start = match.start()

        end = (
            clause_matches[index + 1].start()
            if index + 1 < len(clause_matches)
            else len(main_text)
        )

        clause = main_text[start:end].strip()

        if not clause:
            continue

        if (
            current_clauses
            and current_length + len(clause) > MAX_CHARS
        ):
            add_chunk(
                [28],
                parent + "\n" + "\n".join(current_clauses),
                part
            )

            part += 1
            current_clauses = []
            current_length = 0

        current_clauses.append(clause)
        current_length += len(clause)

    if current_clauses:
        add_chunk(
            [28],
            parent + "\n" + "\n".join(current_clauses),
            part
        )

        part += 1

    # Preserve explanation and illustration together.
    explanation = definition_text[explanation_start:]

    add_chunk(
        [28],
        parent + "\n" + explanation,
        part
    )


# --------------------------------------------------
# 4. Group short definitions
# --------------------------------------------------

current_group = []

def save_group(group):

    if not group:
        return

    numbers = [
        item["number"]
        for item in group
    ]

    combined_text = "\n\n".join(
        item["text"]
        for item in group
    )

    if numbers[0] == 1 and intro:
        combined_text = intro + "\n" + combined_text

    add_chunk(numbers, combined_text)


for unit in units:

    number = unit["number"]
    length = len(unit["text"])

    if number == 28:

        save_group(current_group)
        current_group = []

        split_definition_28(unit)
        continue

    # Keep other long definitions intact for now.
    if length > MAX_CHARS:

        save_group(current_group)
        current_group = []

        add_chunk([number], unit["text"])
        continue

    candidate = current_group + [unit]

    candidate_length = sum(
        len(item["text"])
        for item in candidate
    )

    if (
        current_group
        and candidate_length > MAX_CHARS
    ):
        save_group(current_group)
        current_group = [unit]

    else:
        current_group = candidate


save_group(current_group)


# --------------------------------------------------
# 5. Save chunks as JSONL
# --------------------------------------------------

OUTPUT_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

with OUTPUT_PATH.open(
    "w",
    encoding="utf-8"
) as file:

    for chunk in chunks:
        file.write(
            json.dumps(
                chunk,
                ensure_ascii=False
            ) + "\n"
        )


# --------------------------------------------------
# 6. Display results
# --------------------------------------------------

print("Definitions detected:", len(definitions))
print("Chunks created:", len(chunks))

print("\nCHUNK SIZES")

for chunk in chunks:
    print(
        chunk["chunk_id"],
        "->",
        len(chunk["chunk_text"]),
        "characters"
    )

print("\nSaved to:", OUTPUT_PATH)
