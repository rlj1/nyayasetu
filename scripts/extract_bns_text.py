from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]

pdf_path = ROOT / "data/raw/bns/BNS_2023_Official.pdf"
output_path = ROOT / "data/processed/bns/bns_full_text.txt"

output_path.parent.mkdir(parents=True, exist_ok=True)

reader = PdfReader(pdf_path)

pages = []

for page in reader.pages:
    pages.append(page.extract_text() or "")

text = "\n".join(pages)

output_path.write_text(text, encoding="utf-8")

print(f"Pages extracted: {len(pages)}")
print(f"Characters extracted: {len(text)}")
print(f"Saved to: {output_path}")