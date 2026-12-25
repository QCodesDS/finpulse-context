-- Gold Dimension: Current SCD Type 2 Company Dimension enriched with version history counts.

with version_counts as (
    select
        ticker,
        count(*) as scd_version_count
    from {{ ref('snap_dim_company') }}
    group by ticker
)

select
    s.ticker,
    s.company_name,
    s.company_name_vi,
    s.market,
    s.exchange,
    s.sector,
    s.sector_vi,
    s.entity_type,
    s.currency,
    s.accounting_standard,
    s.sec_cik,
    s.clean_filings_count,
    s.quarantined_filings_count,
    s.latest_period_end,
    s.latest_filed_date,
    s.accounting_quality_tier,
    vc.scd_version_count,
    s.dbt_valid_from as valid_from_utc
from {{ ref('snap_dim_company') }} s
inner join version_counts vc on s.ticker = vc.ticker
where s.dbt_valid_to is null
