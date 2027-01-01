import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.config import DIMENSION, ENV_PATH, INDEX_NAME

load_dotenv(ENV_PATH)

api_key = os.getenv("PINECONE_API_KEY")

if not api_key:
    raise ValueError("PINECONE_API_KEY not found in backend/.env")

pc = Pinecone(api_key=api_key)

existing_indexes = [index.name for index in pc.list_indexes()]

if INDEX_NAME in existing_indexes:
    print(f"Index '{INDEX_NAME}' already exists.")
else:
    pc.create_index(
        name=INDEX_NAME,
        dimension=DIMENSION,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1"
        )
    )
    print(f"Index '{INDEX_NAME}' created successfully.")

info = pc.describe_index(INDEX_NAME)

if info.dimension != DIMENSION or info.metric != "cosine":
    raise SystemExit("Existing index has the wrong dimension or metric.")

print(info)