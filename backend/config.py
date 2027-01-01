"""Settings shared by all NyayaSetu scripts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / "backend" / ".env"
PDF_PATH = ROOT / "data/raw/bns/BNS_2023_Official.pdf"
CHUNKS_PATH = ROOT / "data/processed/bns/bns_chunks.json"

INDEX_NAME = "nyayasetu-bns"
NAMESPACE = "bns_windows"
MODEL_NAME = "all-MiniLM-L6-v2"
DIMENSION = 384
GEMINI_MODEL = "gemini-3.5-flash-lite"