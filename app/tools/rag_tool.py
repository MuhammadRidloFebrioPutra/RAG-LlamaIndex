import asyncio

from app.config import get_embedding, get_settings
from app.database import postgres_url


def get_vector_store():
    from llama_index.vector_stores.postgres import PGVectorStore

    settings = get_settings()
    url = postgres_url(settings.database_url.get_secret_value())
    return PGVectorStore.from_params(
        connection_string=url.render_as_string(hide_password=False),
        async_connection_string=url.set(drivername="postgresql+asyncpg").render_as_string(
            hide_password=False
        ),
        table_name=settings.vector_table,
        embed_dim=settings.embedding_dim,
    )


def query_rag(question: str) -> dict:
    from llama_index.core import VectorStoreIndex

    store = get_vector_store()
    try:
        index = VectorStoreIndex.from_vector_store(store, embed_model=get_embedding())
        nodes = index.as_retriever(similarity_top_k=get_settings().rag_top_k).retrieve(question)
        return {
            "tool": "rag",
            "sources": [
                {"id": node.node.node_id, "text": node.node.get_content(),
                 "score": node.score, "metadata": node.node.metadata}
                for node in nodes
            ],
        }
    finally:
        asyncio.run(store.close())
