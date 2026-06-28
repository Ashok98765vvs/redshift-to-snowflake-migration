"""Validates row counts match between Redshift source and Snowflake target tables."""
import logging
from dataclasses import dataclass
from typing import Optional

import boto3
import snowflake.connector

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    table_name: str
    redshift_count: int
    snowflake_count: int
    match: bool
    delta: int

    def __str__(self) -> str:
        status = "PASS" if self.match else "FAIL"
        return (
            f"[{status}] {self.table_name}: "
            f"Redshift={self.redshift_count:,} | "
            f"Snowflake={self.snowflake_count:,} | "
            f"Delta={self.delta:,}"
        )


class MigrationValidator:
    def __init__(self, redshift_conn, snowflake_conn):
        self.rs = redshift_conn
        self.sf = snowflake_conn

    def get_redshift_count(self, schema: str, table: str) -> int:
        cur = self.rs.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {schema}.{table}")
        return cur.fetchone()[0]

    def get_snowflake_count(self, database: str, schema: str, table: str) -> int:
        cur = self.sf.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {database}.{schema}.{table}")
        return cur.fetchone()[0]

    def validate_table(
        self,
        rs_schema: str,
        sf_database: str,
        sf_schema: str,
        table: str,
    ) -> ValidationResult:
        rs_count = self.get_redshift_count(rs_schema, table)
        sf_count = self.get_snowflake_count(sf_database, sf_schema, table)
        delta = abs(rs_count - sf_count)
        match = rs_count == sf_count
        result = ValidationResult(
            table_name=table,
            redshift_count=rs_count,
            snowflake_count=sf_count,
            match=match,
            delta=delta,
        )
        logger.info(str(result))
        return result

    def validate_all(
        self,
        tables: list,
        rs_schema: str,
        sf_database: str,
        sf_schema: str,
    ) -> list:
        results = []
        for table in tables:
            result = self.validate_table(rs_schema, sf_database, sf_schema, table)
            results.append(result)
        failed = [r for r in results if not r.match]
        logger.info("Validation complete: %d/%d tables passed", len(results) - len(failed), len(results))
        if failed:
            logger.warning("Failed tables: %s", [r.table_name for r in failed])
        return results
