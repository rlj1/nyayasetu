
import json
import os
import re
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer

from backend.config import (
    CHUNKS_PATH,
    ENV_PATH,
    GEMINI_MODEL,
    INDEX_NAME,
    MODEL_NAME,
    NAMESPACE,
)

load_dotenv(ENV_PATH)

TOP_K = 20
MAX_SIMILAR = 4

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
9. Every factual statement must be supported by retrieved text.
10. Do not combine different subsections into one definition.
11. Do not reconstruct missing definitions from memory.
12. Prefer an incomplete but accurate answer over assumptions.

When the question describes a situation:
- Name the most specific offence that fits, then related ones.
- Say which facts the answer depends on.
- State the punishment if it is in the context.

Keep the answer concise: maximum 6 sentences.
"""


def load_sections():
    sections = {}

    chunks = json.loads(
        CHUNKS_PATH.read_text(encoding="utf-8")
    )

    for chunk in chunks:
        section = sections.setdefault(
            chunk["section"],
            {"title": chunk["title"], "text": ""}
        )
        section["text"] += chunk["text"] + "\n"

    return sections


def named_sections(question, sections):
    q = question.lower()
    found = []

    groups = re.findall(
        r"\bsections?\s+(\d+(?:\s*(?:,|and|or|&)\s*\d+)*)",
        q
    )

    for group in groups:
        found += [
            int(number)
            for number in re.findall(r"\d+", group)
        ]

    found += [
        number
        for number, section in sections.items()
        if re.search(
            rf"\b{re.escape(section['title'].lower())}\b",
            q
        )
    ]

    return [
        number
        for number in dict.fromkeys(found)
        if number in sections
    ]


def suggested_sections(question, sections, client):
    titles = "\n".join(
        f"{number}: {section['title']}"
        for number, section in sections.items()
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"Section list:\n{titles}\n\nQuestion: {question}",
        config=types.GenerateContentConfig(
            system_instruction=(
                "Pick up to 5 sections from the list that are most "
                "likely to answer the question. Consider what offence "
                "the facts describe, not only matching words. Reply "
                "with section numbers only, separated by commas."
            ),
            temperature=0,
            max_output_tokens=500,
        ),
    )

    numbers = [
        int(number)
        for number in re.findall(r"\d+", response.text or "")
    ]

    return [
        number
        for number in dict.fromkeys(numbers)
        if number in sections
    ][:5]


@lru_cache(maxsize=1)
def get_rag_components():
    pinecone_key = os.getenv("PINECONE_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    if not pinecone_key or not gemini_key:
        raise ValueError("Missing Pinecone or Gemini API key.")

    sections = load_sections()

    model = SentenceTransformer(
        MODEL_NAME,
        token=False
    )

    index = Pinecone(
        api_key=pinecone_key
    ).Index(INDEX_NAME)

    client = genai.Client(api_key=gemini_key)

    return sections, model, index, client


def answer_question(question):
    sections, model, index, client = get_rag_components()

    query_vector = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    results = index.query(
        vector=query_vector,
        top_k=TOP_K,
        include_metadata=True,
        namespace=NAMESPACE,
    )

    named = named_sections(question, sections)

    suggested = suggested_sections(
        question, sections, client
    )

    chosen = list(dict.fromkeys(named + suggested))

    similar = [
        int(match["metadata"]["section"])
        for match in results["matches"]
    ]

    similar = [
        number
        for number in dict.fromkeys(similar)
        if number not in chosen
    ]

    selected = chosen + similar[:MAX_SIMILAR]

    if not selected:
        return {
            "question": question,
            "answer": "No relevant legal provisions found.",
            "retrieved": [],
        }

    context_parts = []
    retrieved = []

    for number in selected:
        section = sections[number]

        retrieved.append({
            "section": number,
            "title": section["title"],
        })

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
            max_output_tokens=1000,
        ),
    )

    return {
        "question": question,
        "answer": response.text or "Gemini returned an empty response.",
        "retrieved": retrieved,
    }
