# NyayaSetu
### Evidence-Grounded Legal Intelligence System

NyayaSetu is a Retrieval-Augmented Generation (RAG) application that helps users explore the **Bharatiya Nyaya Sanhita (BNS), 2023** using everyday-language questions.

It combines semantic search, section-aware retrieval, and Google Gemini to generate answers grounded in the official BNS text.

## Key Features

- Ask legal questions in natural language.
- Retrieve relevant BNS sections using semantic search.
- Identify sections by number or title.
- Use Gemini to identify potentially relevant sections from everyday-language queries.
- Generate answers using full statutory section text as context.
- Display retrieved sections alongside the generated answer.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, Bootstrap |
| Backend | Python, FastAPI |
| LLM | Google Gemini |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector Database | Pinecone |
| Document Processing | pdfplumber |

## RAG Pipeline

### 1. Document Ingestion

Built a section-aware ingestion pipeline for the official BNS 2023 PDF.

- Parsed the document from page 74 into section-wise JSON chunks.
- Extracted **358 unique sections and 386 chunks**.
- Skipped chapter headings, subheadings, and page noise.
- Fixed paragraph splits around wrapped statutory references.
- Added validation to detect missing or duplicate sections.

### 2. Embedding and Indexing

Improved retrieval for long statutory sections.

- Generated overlapping word windows to reduce information loss from long chunks.
- Included section titles in embedding text.
- Used `all-MiniLM-L6-v2` to generate 384-dimensional embeddings.
- Uploaded vectors to Pinecone under the `bns_windows` namespace.
- Validated existing index dimensions and similarity metric before ingestion.

### 3. Querying and Retrieval

Implemented a multi-stage retrieval approach.

- Identifies sections explicitly mentioned by number or title.
- Uses Gemini to suggest relevant sections for everyday-language questions.
- Combines identified sections with semantic search results.
- Supplies full statutory section text to the LLM as context.
- Increased the output token limit to support more complete answers.
- Supports multiple questions in a single CLI session with request-level error handling.

### 4. API and Web Application

- Exposes the RAG pipeline through a FastAPI backend.
- Provides a `/health` endpoint for backend connectivity checks.
- Provides a `/ask` endpoint for legal questions.
- Uses a React frontend to display answers and retrieved BNS sections.

## Architecture

```text
Official BNS 2023 PDF
        |
        v
Document Ingestion
        |
        v
Section-wise JSON Chunks
        |
        v
Overlapping Text Windows
        |
        v
Sentence Transformer Embeddings
        |
        v
Pinecone Vector Database
        |
        v
User Question
        |
        v
Section Identification
+ Gemini Section Suggestions
+ Semantic Retrieval
        |
        v
Full Section Context
        |
        v
Google Gemini
        |
        v
FastAPI Backend
        |
        v
React Web Application
```

## Project Structure

```text
nyayasetu/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   └── rag_service.py
│   ├── config.py
│   └── .env
├── data/
│   ├── raw/
│   │   └── bns/
│   └── processed/
│       └── bns/
├── frontend/
├── scripts/
│   ├── ingest_bns.py
│   ├── create_pinecone_index.py
│   ├── embed_and_upload.py
│   └── ask_nyayasetu.py
└── README.md
```

## Running Locally

### Backend

Install the Python dependencies and configure the environment variables:

```text
PINECONE_API_KEY=your_pinecone_api_key
GEMINI_API_KEY=your_gemini_api_key
```

Start the FastAPI server from the project root:

```bash
uvicorn backend.app.main:app --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

### Frontend

From the frontend directory:

```bash
npm install
npm run dev
```

Open the local Vite URL shown in the terminal.

## Scope and Limitations

- Currently focused on the Bharatiya Nyaya Sanhita, 2023.
- Provides legal information and statutory section references, not professional legal advice.
- Retrieval and generated answers may require verification against the official statutory text and the facts of a particular case.

## Future Improvements

- Deploy the frontend and backend.
- Add source-level citations and more transparent retrieval.
- Evaluate retrieval quality and answer grounding across a wider range of legal queries.
