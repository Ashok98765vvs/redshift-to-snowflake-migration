"""05_validate_migration.py

Validation script: compares row counts and checksums between
Redshift (source) and Snowflake (target) after migration.
Author: Ashok Chowdary
"""
import os
import logging
from dataclasses import dataclass
from typing import List

import psycopg2
import snowflake.connector
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    table_name: str
    redshift_rows: int
    snowflake_rows: int
    rows_match: bool
    redshift_checksum: str
    snowflake_checksum: str
    checksums_match: bool

    @property
    def passed(self) -> bool:
        return self.rows_match and self.checksums_match


def get_redshift_conn():
    return psycopg2.connect(
        host=os.getenv("REDSHIFT_HOST"),
        port=int(os.getenv("REDSHIFT_PORT", 5439)),
        dbname=os.getenv("REDSHIFT_DB"),
        user=os.getenv("REDSHIFT_USER"),
        password=os.getenv("REDSHIFT_PASSWORD"),
    )


def get_snowflake_conn():
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
    )


def validate_table(table: str, rs_conn, sf_conn) -> ValidationResult:
    """Validate row count and checksum for a single table."""
    # Row counts
    rs_cur = rs_conn.cursor()
    rs_cur.execute(f"SELECT COUNT(*) FROM {table}")
    rs_rows = rs_cur.fetchone()[0]

    sf_cur = sf_conn.cursor()
    sf_cur.execute(f"SELECT COUNT(*) FROM {table}")
    sf_rows = sf_cur.fetchone()[0]

    # Checksum via MD5 on concatenated key columns
    checksum_sql = f"""
        SELECT MD5(LISTAGG(id || '-' || updated_at, ',') WITHIN GROUP (ORDER BY id))
        FROM {table}
    """
    rs_cur.execute(checksum_sql)
    rs_checksum = rs_cur.fetchone()[0] or ""

    sf_cur.execute(checksum_sql.replace("LISTAGG", "LISTAGG").replace(
        "WITHIN GROUP (ORDER BY id)", "WITHIN GROUP (ORDER BY id)"
    ))
    sf_checksum = sf_cur.fetchone()[0] or ""

    return ValidationResult(
        table_name=table,
        redshift_rows=rs_rows,
        snowflake_rows=sf_rows,
        rows_match=(rs_rows == sf_rows),
        redshift_checksum=rs_checksum,
        snowflake_checksum=sf_checksum,
        checksums_match=(rs_checksum == sf_checksum),
    )


def run_validation(tables: List[str]) -> None:
    rs_conn = get_redshift_conn()
    sf_conn = get_snowflake_conn()
    results = []

    for table in tables:
        log.info(f"Validating table: {table}")
        result = validate_table(table, rs_conn, sf_conn)
        results.append(result)
        status = "PASS" if result.passed else "FAIL"
        log.info(
            f"  {status} | rows: {result.redshift_rows} vs {result.snowflake_rows} "
            f"| checksums match: {result.checksums_match}"
        )

    rs_conn.close()
    sf_conn.close()

    # Summary
    df = pd.DataFrame([vars(r) for r in results])
    print("\n" + "=" * 60)
    print("MIGRATION VALIDATION SUMMARY")
    print("=" * 60)
    print(df[["table_name", "redshift_rows", "snowflake_rows", "rows_match", "checksums_match", "passed"]].to_string(index=False))
    passed = df["passed"].sum()
    print(f"\n{passed}/{len(df)} tables passed validation")
    if passed < len(df):
        raise SystemExit("Migration validation FAILED! Check logs above.")


if __name__ == "__main__":
    TABLES_TO_VALIDATE = [
        "loans",
        "borrowers",
        "payments",
        "loan_applications",
        "credit_scores",
    ]
    run_validation(TABLES_TO_VALIDATE)
