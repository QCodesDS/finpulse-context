-- Staging view: Quarantined accounting contract violations (Dead-Letter Queue).

select
    quarantine_id,
    source,
    ticker,
    fiscal_period_end,
    filed_date,
    failure_reason,
    raw_payload_json,
    quarantined_at_utc,
    batch_id
from {{ source('raw_iceberg', 'quarantine_accounting_errors') }}
