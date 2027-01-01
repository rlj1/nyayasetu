from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.rag_service import answer_question

app = FastAPI(
    title="NyayaSetu API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://nyayasetu-bns.vercel.app"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "NyayaSetu",
    }


@app.get("/")
def root():
    return {"message": "Welcome to NyayaSetu"}


@app.post("/ask")
def ask_question(request: QuestionRequest):
    try:
        return answer_question(request.question.strip())

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to process question: {str(error)}",
        )
