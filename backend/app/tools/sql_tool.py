import sqlite3
import logging
import os
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _get_connection():
    os.makedirs(os.path.dirname(settings.SQLITE_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(settings.SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_sample_data():
    """Creates sample tables for demo purposes."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS research_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            query TEXT NOT NULL,
            answer_summary TEXT,
            tools_used TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_type TEXT,
            chunks_count INTEGER,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS market_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL,
            unit TEXT,
            period TEXT,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        INSERT OR IGNORE INTO market_data (id, company, metric, value, unit, period)
        VALUES
            (1, 'TechCorp', 'revenue', 4500000, 'USD', 'Q3-2024'),
            (2, 'TechCorp', 'growth_rate', 23.5, 'percent', 'Q3-2024'),
            (3, 'CompetitorX', 'revenue', 3800000, 'USD', 'Q3-2024'),
            (4, 'CompetitorX', 'growth_rate', 18.2, 'percent', 'Q3-2024');
    """)
    conn.commit()
    conn.close()


async def sql_query(query: str) -> dict:
    """
    Execute a read-only SQL query against the local SQLite database.
    Only SELECT statements are allowed for safety.
    """
    try:
        _init_sample_data()

        # Safety: only allow SELECT
        stripped = query.strip().upper()
        if not stripped.startswith("SELECT") and not stripped.startswith("WITH"):
            return {
                "success": False,
                "error": "Only SELECT queries are allowed for safety reasons.",
                "query": query
            }

        conn = _get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        conn.close()

        data = [dict(zip(columns, row)) for row in rows]

        return {
            "success": True,
            "columns": columns,
            "rows": data,
            "row_count": len(data),
            "query": query
        }

    except Exception as e:
        logger.error(f"SQL query failed: {e}")
        return {"success": False, "error": str(e), "query": query}


async def get_schema() -> dict:
    """Returns available tables and their columns."""
    try:
        _init_sample_data()
        conn = _get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]

        schema = {}
        for table in tables:
            cursor.execute(f"PRAGMA table_info({table})")
            schema[table] = [{"name": r[1], "type": r[2]} for r in cursor.fetchall()]
        conn.close()
        return {"tables": schema}
    except Exception as e:
        return {"error": str(e)}


SQL_TOOL_DEFINITION = {
    "name": "sql_query",
    "description": (
        "Query the local structured database using SQL SELECT statements. "
        "Use this for retrieving stored research sessions, uploaded document records, "
        "and any structured/tabular data. Only SELECT queries are permitted."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A valid SQL SELECT statement to execute against the database"
            }
        },
        "required": ["query"]
    }
}
