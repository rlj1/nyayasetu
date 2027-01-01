import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.config import CHUNKS_PATH, ENV_PATH, INDEX_NAME, MODEL_NAME, NAMESPACE

load_dotenv(ENV_PATH)

API_KEY = os.getenv("PINECONE_API_KEY")
BATCH_SIZE = 100
WINDOW_WORDS = 150
STEP_WORDS = 120


def windows(chunk):
    """Overlapping pieces short enough for MiniLM, each with its title."""
    words = chunk["text"].split()
    heading = f"Section {chunk['section']}: {chunk['title']}"
    overlap = WINDOW_WORDS - STEP_WORDS

    for start in range(0, max(len(words) - overlap, 1), STEP_WORDS):
        body = " ".join(words[start:start + WINDOW_WORDS])
        yield f"{chunk['chunk_id']}_w{start}", f"{heading}\n{body}"


def main():
    if not API_KEY:
        raise ValueError("PINECONE_API_KEY not found.")

    chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
    print(f"Loaded {len(chunks)} chunks.")

    print("Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME, token=False)

    pc = Pinecone(api_key=API_KEY)
    index = pc.Index(INDEX_NAME)

    pieces = [
        (piece_id, text, chunk)
        for chunk in chunks
        for piece_id, text in windows(chunk)
    ]

    # Clear old vectors so re-chunking leaves nothing stale behind.
    if NAMESPACE in index.describe_index_stats().namespaces:
        index.delete(delete_all=True, namespace=NAMESPACE)

    print(f"Uploading {len(pieces)} vectors to namespace: {NAMESPACE}")

    for start in range(0, len(pieces), BATCH_SIZE):
        batch = pieces[start:start + BATCH_SIZE]

        embeddings = model.encode(
            [text for _, text, _ in batch],
            normalize_embeddings=True
        )

        index.upsert(
            vectors=[
                {
                    "id": piece_id,
                    "values": embedding.tolist(),
                    "metadata": {
                        "section": chunk["section"],
                        "title": chunk["title"]
                    }
                }
                for (piece_id, _, chunk), embedding in zip(batch, embeddings)
            ],
            namespace=NAMESPACE
        )

        print(f"Uploaded {start + len(batch)}/{len(pieces)}")

    print("Upload completed!")


if __name__ == "__main__":
    main()