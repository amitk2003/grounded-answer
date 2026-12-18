from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .verification import summarize, verify


class VerifyRequest(BaseModel):
    reference: str = Field(min_length=1, max_length=100_000)
    answer: str = Field(min_length=1, max_length=20_000)


app = FastAPI(title="Grounded API", version="1.0.0")


def _origins() -> list[str]:
    import os
    configured = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    return [origin.strip() for origin in configured.split(",") if origin.strip()]


app.add_middleware(
    CORSMiddleware, allow_origins=_origins(), allow_credentials=True,
    allow_methods=["GET", "POST"], allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/verify")
def verify_answer(request: VerifyRequest):
    results = verify(request.reference, request.answer)
    if not results:
        raise HTTPException(status_code=422, detail="Answer must contain at least one claim.")
    return {"claims": [result.to_dict() for result in results], "summary": summarize(results)}
