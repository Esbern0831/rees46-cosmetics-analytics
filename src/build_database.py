"""Load the five monthly CSV files into a typed DuckDB table.

Usage:
    .venv\\Scripts\\python.exe -m src.build_database
"""

from __future__ import annotations

import time

import duckdb

from src.config import CSV_GLOB, DB_PATH, ensure_directories


def main() -> None:
    ensure_directories()
    if not DB_PATH.parent.exists():
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = duckdb.connect(str(DB_PATH))
    connection.execute("SET threads = 8")
    started = time.perf_counter()
    connection.execute(
        f"""
        CREATE OR REPLACE TABLE events AS
        SELECT
            strptime(event_time, '%Y-%m-%d %H:%M:%S UTC') AS event_time,
            lower(event_type) AS event_type,
            product_id,
            category_id,
            NULLIF(trim(category_code), '') AS category_code,
            NULLIF(trim(brand), '') AS brand,
            price,
            user_id,
            user_session,
            parse_filename(filename) AS source_file
        FROM read_csv(
            '{CSV_GLOB}',
            header = true,
            filename = true,
            union_by_name = true,
            columns = {{
                'event_time': 'VARCHAR',
                'event_type': 'VARCHAR',
                'product_id': 'BIGINT',
                'category_id': 'BIGINT',
                'category_code': 'VARCHAR',
                'brand': 'VARCHAR',
                'price': 'DOUBLE',
                'user_id': 'BIGINT',
                'user_session': 'VARCHAR'
            }}
        )
        """
    )
    rows = connection.execute("SELECT count(*) FROM events").fetchone()[0]
    elapsed = time.perf_counter() - started
    print(f"Loaded {rows:,} events into {DB_PATH} in {elapsed:.1f}s")
    print(connection.execute("DESCRIBE events").fetchdf().to_string(index=False))

    # Exact duplicate event rows are treated as logging duplicates. They are
    # concentrated in remove_from_cart events; purchase rows are almost
    # unaffected (905 extra rows out of 1.287M purchases in the raw data).
    # Keep `events` as the raw landing table and build `events_clean` for all
    # downstream analysis so the cleaning decision is explicit and auditable.
    connection.execute(
        """
        CREATE OR REPLACE TABLE events_clean AS
        SELECT DISTINCT
            event_time, event_type, product_id, category_id, category_code,
            brand, price, user_id, user_session
        FROM events
        """
    )
    clean_rows = connection.execute("SELECT count(*) FROM events_clean").fetchone()[0]
    print(
        f"events_clean: {clean_rows:,} rows "
        f"({rows - clean_rows:,} exact duplicate rows removed, "
        f"{(rows - clean_rows) / rows:.2%})"
    )
    connection.close()


if __name__ == "__main__":
    main()
