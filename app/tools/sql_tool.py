from sqlalchemy import text
import sqlglot
from sqlglot import exp

from app.config import ConfigurationError, get_llm, get_settings
from app.database import get_sql_engine


def query_sql(question: str) -> dict:
    """Terjemahkan pertanyaan ke SQL, lalu jalankan dalam transaksi read-only."""
    from llama_index.core import SQLDatabase
    from llama_index.core.embeddings import MockEmbedding
    from llama_index.core.indices.struct_store.sql_query import NLSQLTableQueryEngine

    settings = get_settings()
    if not settings.tables:
        raise ConfigurationError("SQL_TABLES belum diisi.")
    engine = get_sql_engine()
    database = SQLDatabase(engine, include_tables=settings.tables, sample_rows_in_table_info=0)
    query_engine = NLSQLTableQueryEngine(
        sql_database=database,
        tables=settings.tables,
        llm=get_llm(),
        embed_model=MockEmbedding(embed_dim=1),
        sql_only=True,
        synthesize_response=False,
    )
    response = query_engine.query(question)
    statement = response.metadata["sql_query"]
    statements = sqlglot.parse(statement, read="postgres")
    if (
        len(statements) != 1
        or not isinstance(statements[0], (exp.Select, exp.Union, exp.Intersect, exp.Except))
        or any(isinstance(node, (exp.DML, exp.DDL, exp.Command)) for node in statements[0].walk())
    ):
        raise ValueError("Tool SQL hanya menerima satu query SELECT.")
    with engine.connect() as connection, connection.begin():
        connection.execute(text("SET TRANSACTION READ ONLY"))
        connection.execute(text(f"SET LOCAL statement_timeout = {settings.sql_timeout_ms}"))
        result = connection.execute(text(statement))
        rows = result.mappings().fetchmany(settings.sql_max_rows + 1)
        return {
            "tool": "sql",
            "sql": statement,
            "rows": [dict(row) for row in rows[: settings.sql_max_rows]],
            "truncated": len(rows) > settings.sql_max_rows,
        }
