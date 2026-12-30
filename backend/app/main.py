from fastapi import FastAPI

app = FastAPI(
    title="NyayaSetu API",
    description="Evidence-grounded legal research assistant for the Bharatiya Nyaya Sanhita, 2023.",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "NyayaSetu",
        "version": "0.1.0",
    }


@app.get("/")
def root():
    return {
        "message": "Welcome to NyayaSetu API",
        "docs": "/docs",
    }