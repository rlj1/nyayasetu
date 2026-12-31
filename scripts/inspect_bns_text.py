
from pathlib import Path
import re
from collections import Counter

# Load extracted BNS text
text_path = Path("data/processed/bns/bns_full_text.txt")

text = text_path.read_text(encoding="utf-8")

# Start from the actual legal provisions, not the index
start = text.rfind("Chapters and Sections")
legal_text = text[start:]

# Detect section numbers at the beginning of a line.
# Supports both "115. (1)" and "115.(1)" formats.
pattern = r"(?m)^[ \t]*(\d{1,3})\.(?=[ \t]|\()"

numbers = [
    int(match.group(1))
    for match in re.finditer(pattern, legal_text)
]

# Validate detected section numbers
found = set(numbers)
expected = set(range(1, 359))

missing = sorted(expected - found)
duplicates = sorted(
    number
    for number, count in Counter(numbers).items()
    if count > 1
)

# Display results
print("Candidate section starts:", len(numbers))
print("Unique section numbers:", len(found))
print("Missing numbers:", missing)
print("Duplicate numbers:", duplicates)

# Show the first 10 detected sections for visual inspection
print("\nFIRST 10 DETECTED SECTIONS")

matches = list(re.finditer(pattern, legal_text))

for match in matches[:10]:
    number = int(match.group(1))
    start_index = match.start()
    end_index = start_index + 180

    snippet = legal_text[start_index:end_index]
    print(f"\n{number} -> {snippet}")
