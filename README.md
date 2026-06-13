# redshift-to-snowflake-migration

## Overview
A complete **zero-downtime migration playbook** from Amazon Redshift to Snowflake, including Python migration scripts, SQL conversion utilities, performance benchmarks, and a production-ready runbook based on real-world experience.

## Migration Architecture
```
Amazon Redshift (Source)
    ↓
Step 1: Schema Export & Conversion (Python + sqlglot)
    ↓
Step 2: Data Export → S3 (UNLOAD)
    ↓
Step 3: S3 → Snowflake COPY INTO (Parallel)
    ↓
Step 4: dbt Model Rewrite & Validation
    ↓
Step 5: Traffic Cutover (DNS/Connection String swap)
    ↓
Snowflake (Target) - Zero Downtime
```

## Tech Stack
- **Source:** Amazon Redshift
- **Target:** Snowflake
- **Intermediate Storage:** AWS S3
- **Schema Conversion:** Python + sqlglot
- **Validation:** Python (pandas, snowflake-connector)
- **Transformation:** dbt Core

## Project Structure
```
redshift-to-snowflake-migration/
├── scripts/
│   ├── 01_export_schema.py          # Export DDL from Redshift
│   ├── 02_convert_schema.py         # Convert Redshift SQL → Snowflake
│   ├── 03_unload_to_s3.py           # UNLOAD data from Redshift to S3
│   ├── 04_load_to_snowflake.py      # COPY INTO Snowflake from S3
│   └── 05_validate_migration.py     # Row count + checksum validation
├── runbook/
│   └── MIGRATION_RUNBOOK.md         # Step-by-step production runbook
├── benchmarks/
│   └── query_performance_comparison.md
└── README.md
```

## Key Migration Challenges Solved
| Challenge | Solution |
|---|---|
| LISTAGG → LISTAGG (same) | No change needed |
| GETDATE() | Replaced with CURRENT_TIMESTAMP() |
| NVL() | Replaced with COALESCE() |
| ISNULL() | Replaced with COALESCE() |
| Distribution keys | Removed (Snowflake auto-manages) |
| Redshift SORTKEY | Removed (Snowflake uses micro-partitions) |
| VARCHAR(MAX) | Changed to VARCHAR(16777216) |

## Performance Results (Before vs After)
| Query Type | Redshift | Snowflake | Improvement |
|---|---|---|---|
| Full table scan (100M rows) | 4m 32s | 58s | **4.7x faster** |
| Aggregation query | 1m 15s | 18s | **4.2x faster** |
| JOIN (5 tables) | 2m 45s | 35s | **4.7x faster** |
| Concurrent users (20) | Degraded | Stable | **No degradation** |
| Storage cost | $2,400/mo | $850/mo | **65% reduction** |

## Zero-Downtime Strategy
1. Run both Redshift and Snowflake in parallel for 2 weeks
2. Dual-write all new data to both warehouses
3. Validate row counts + checksums match 100%
4. Switch read traffic to Snowflake at off-peak hours
5. Monitor for 48 hours before decommissioning Redshift

## Author
**Ashok Chowdary** | [LinkedIn](https://linkedin.com/in/ashok98765vvs) | [GitHub](https://github.com/Ashok98765vvs)
