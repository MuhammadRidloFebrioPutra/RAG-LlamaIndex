import logging
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.agents.aggregator import AggregatorAgent
from app.config import ConfigurationError, get_settings

logger = logging.getLogger(__name__)
app = FastAPI(title=get_settings().app_name)
agent = AggregatorAgent()


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000, pattern=r"\S")
    mode: Literal["sql", "rag", "hybrid"] = "hybrid"


class QueryResponse(BaseModel):
    answer: str
    results: list[dict]


@app.get("/health")
def health():
    """Liveness saja; tidak memanggil database atau API model."""
    return {"status": "ok"}


@app.post("/api/v1/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    try:
        return await agent.query(request.question.strip(), request.mode)
    except ConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Query agent gagal")
        raise HTTPException(status_code=502, detail="Layanan AI atau database gagal memproses pertanyaan.") from exc
