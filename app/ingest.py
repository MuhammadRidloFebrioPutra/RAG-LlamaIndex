"""Jalankan: python -m app.ingest ./data (file .txt dan .md)."""
import argparse
import asyncio
from pathlib import Path

from app.config import get_embedding
from app.tools.rag_tool import get_vector_store


def ingest(directory: Path) -> int:
    from llama_index.core import Document, StorageContext, VectorStoreIndex
    from llama_index.core.node_parser import SentenceSplitter

    if not directory.is_dir():
        raise ValueError(f"Folder tidak ditemukan: {directory}")
    documents = [
        Document(text=path.read_text(encoding="utf-8"), metadata={"file_name": path.name})
        for path in sorted(directory.rglob("*"))
        if path.is_file() and path.suffix.lower() in {".txt", ".md"}
    ]
    if not documents:
        raise ValueError("Folder tidak berisi dokumen .txt atau .md.")
    store = get_vector_store()
    try:
        VectorStoreIndex.from_documents(
            documents,
            storage_context=StorageContext.from_defaults(vector_store=store),
            embed_model=get_embedding(),
            transformations=[SentenceSplitter(chunk_size=512, chunk_overlap=50)],
        )
    finally:
        asyncio.run(store.close())
    return len(documents)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(f"{ingest(args.directory)} dokumen berhasil diindeks.")
