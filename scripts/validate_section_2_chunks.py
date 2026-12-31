
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = ROOT / "data/processed/bns/section_2_chunks.jsonl"

chunks = [
    json.loads(line)
    for line in INPUT_PATH.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

# Collect all represented definition numbers.
represented = set()

for chunk in chunks:
    represented.update(chunk["definition_numbers"])

expected = set(range(1, 40))

checks = {
    "39 definitions represented": represented == expected,
    "No missing definitions": not (expected - represented),
    "No unexpected definitions": not (represented - expected),
    "All chunks have text": all(
        chunk["chunk_text"].strip() for chunk in chunks
    ),
    "All chunks have IDs": all(
        chunk["chunk_id"] for chunk in chunks
    ),
    "Unique chunk IDs": len({
        chunk["chunk_id"] for chunk in chunks
    }) == len(chunks),
    "Definition 28 has four chunks": sum(
        chunk["definition_numbers"] == [28]
        for chunk in chunks
    ) == 4,
}

print("Total chunks:", len(chunks))
print("Definitions represented:", len(represented))

print("\nVALIDATION RESULTS")

for name, passed in checks.items():
    print(f"{name}: {'PASS' if passed else 'FAIL'}")

if not all(checks.values()):
    raise ValueError("Section 2 validation failed.")

print("\nSECTION 2 VALIDATION PASSED")
