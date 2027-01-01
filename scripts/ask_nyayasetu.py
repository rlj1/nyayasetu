import json
import os
import re
import sys
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.config import (
    CHUNKS_PATH, ENV_PATH, GEMINI_MODEL, INDEX_NAME, MODEL_NAME, NAMESPACE
)

load_dotenv(ENV_PATH)

TOP_K = 20           # window matches fetched from Pinecone
MAX_SIMILAR = 4      # extra sections added besides those named

SYSTEM_PROMPT = """
You are NyayaSetu, a legal information assistant
specializing in the Bharatiya Nyaya Sanhita (BNS), 2023.
 
Answer using only the supplied legal context.
 
Rules:
1. Do not invent legal provisions, section numbers or punishments.
2. Use the section numbers supplied in the context.
3. Never confuse a chunk ID with a legal section number.
4. Explain differences between relevant sections when necessary.
5. If the context is insufficient, clearly say so.
6. Cite supporting BNS section numbers.
7. Distinguish the exact law from your explanation.
8. Do not present your response as professional legal advice.
9. Every factual statement must be supported by the retrieved text.
10. Do not combine different subsections into one definition.
11. Do not reconstruct missing definitions from memory.
12. Prefer an incomplete but accurate answer over assumptions.
 
When the question describes a situation:
- Name the most specific offence that fits, then any related ones.
- Say which facts the answer depends on, such as whether
  money or property was actually handed over.
- State the punishment if it is in the context.
 
Keep the answer concise: maximum 6 sentences.
"""
 
 
def load_sections():
    """Rebuild full sections from the chunk file."""
    sections = {}
 
    for chunk in json.loads(CHUNKS_PATH.read_text(encoding="utf-8")):
        section = sections.setdefault(
            chunk["section"], {"title": chunk["title"], "text": ""}
        )
        section["text"] += chunk["text"] + "\n"
 
    return sections
 
 
def named_sections(question, sections):
    """Sections the question names by number or by exact title."""
    q = question.lower()
    found = []
 
    for group in re.findall(
        r"\bsections?\s+(\d+(?:\s*(?:,|and|or|&)\s*\d+)*)", q
    ):
        found += [int(number) for number in re.findall(r"\d+", group)]
 
    found += [
        number
        for number, section in sections.items()
        if re.search(rf"\b{re.escape(section['title'].lower())}\b", q)
    ]
 
    return [number for number in dict.fromkeys(found) if number in sections]
 
 
def suggested_sections(question, sections, client):
    """Let Gemini map everyday wording to likely sections by title."""
    titles = "\n".join(f"{n}: {s['title']}" for n, s in sections.items())
 
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"Section list:\n{titles}\n\nQuestion: {question}",
        config=types.GenerateContentConfig(
            system_instruction=(
                "Pick up to 5 sections from the list that are most likely "
                "to answer the question. Consider what offence the facts "
                "describe, not only matching words. Reply with section "
                "numbers only, separated by commas."
            ),
            temperature=0,
            max_output_tokens=500
        )
    )
 
    numbers = [int(n) for n in re.findall(r"\d+", response.text or "")]
    return [n for n in dict.fromkeys(numbers) if n in sections][:5]
 
 
def answer(question, sections, model, index, client):
    query_vector = model.encode(
        question, normalize_embeddings=True
    ).tolist()
 
    results = index.query(
        vector=query_vector,
        top_k=TOP_K,
        include_metadata=True,
        namespace=NAMESPACE
    )
 
    named = named_sections(question, sections)
 
    suggested = suggested_sections(question, sections, client)
    chosen = list(dict.fromkeys(named + suggested))
 
    similar = [int(m["metadata"]["section"]) for m in results["matches"]]
    similar = [n for n in dict.fromkeys(similar) if n not in chosen]
 
    selected = chosen + similar[:MAX_SIMILAR]
 
    if not selected:
        print("No relevant legal provisions found.")
        return
 
    print("\nRetrieved:")
    context_parts = []
 
    for number in selected:
        section = sections[number]
        print(f"  Section {number} - {section['title']}")
        context_parts.append(
            f"BNS Section: {number}\n"
            f"Section Title: {section['title']}\n"
            f"Legal Text:\n{section['text']}"
        )
 
    context = "\n\n".join(context_parts)
 
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"""
Question:
{question}
 
Retrieved BNS context:
{context}
 
Answer the question using only this context.
""",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
            max_output_tokens=1000
        )
    )
 
    print("\n" + "=" * 60)
    print("NYAYASETU ANSWER")
    print("=" * 60)
    print(response.text or "Gemini returned an empty response.")
 
 
def main():
    pinecone_key = os.getenv("PINECONE_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
 
    if not pinecone_key or not gemini_key:
        raise ValueError("Missing Pinecone or Gemini API key.")
 
    print("Loading...")
    sections = load_sections()
    model = SentenceTransformer(MODEL_NAME, token=False)
    index = Pinecone(api_key=pinecone_key).Index(INDEX_NAME)
    client = genai.Client(api_key=gemini_key)
 
    while True:
        question = input("\nAsk NyayaSetu (blank to quit): ").strip()
 
        if not question:
            break
 
        try:
            answer(question, sections, model, index, client)
        except Exception as error:  # e.g. rate limit or network failure
            print(f"Request failed: {error}")
 
 
if __name__ == "__main__":
    main()