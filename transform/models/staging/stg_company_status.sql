-- Staging status summary per company feeding the SCD Type 2 company dimension snapshot.

with clean_agg as (
    select
        ticker,
        count(*) as clean_filings_count,
        max(fiscal_period_end) as latest_period_end,
        max(filed_date) as latest_filed_date
    from {{ ref('stg_financial_facts') }}
    group by ticker
),

quarantine_agg as (
    select
        ticker,
        count(*) as quarantined_filings_count
    from {{ ref('stg_quarantine_errors') }}
    group by ticker
)

select
    r.ticker,
    r.company_name,
    r.company_name_vi,
    r.market,
    r.exchange,
    r.sector,
    r.sector_vi,
    r.entity_type,
    r.currency,
    r.accounting_standard,
    r.sec_cik,
    coalesce(c.clean_filings_count, 0) as clean_filings_count,
    coalesce(q.quarantined_filings_count, 0) as quarantined_filings_count,
    c.latest_period_end,
    c.latest_filed_date,
    case
        when coalesce(c.clean_filings_count, 0) = 0 then 'NO_DATA'
        when coalesce(q.quarantined_filings_count, 0) = 0 then 'EXCELLENT'
        when (
            100.0 * coalesce(c.clean_filings_count, 0)
            / nullif(coalesce(c.clean_filings_count, 0) + coalesce(q.quarantined_filings_count, 0), 0)
        ) >= 95.0 then 'GOOD'
        else 'WATCH'
    end as accounting_quality_tier
from {{ source('raw_iceberg', 'company_registry') }} r
left join clean_agg c on r.ticker = c.ticker
left join quarantine_agg q on r.ticker = q.ticker
