-- Gold Mart: Per-Company Accounting Data Contract SLA & Balance Sheet Audit Precision.

with clean_stats as (
    select
        ticker,
        count(*) as clean_filings,
        round(avg(balance_sheet_diff_pct), 4) as avg_bs_diff_pct,
        round(max(balance_sheet_diff_pct), 4) as max_bs_diff_pct,
        max(filed_date) as latest_filed_date
    from {{ ref('stg_financial_facts') }}
    group by ticker
),

quarantine_stats as (
    select
        ticker,
        count(*) as quarantined_filings
    from {{ ref('stg_quarantine_errors') }}
    group by ticker
)

select
    c.ticker,
    c.company_name,
    c.market,
    c.accounting_standard,
    coalesce(cs.clean_filings, 0) as clean_filings,
    coalesce(qs.quarantined_filings, 0) as quarantined_filings,
    round(
        100.0 * coalesce(cs.clean_filings, 0)
        / nullif(coalesce(cs.clean_filings, 0) + coalesce(qs.quarantined_filings, 0), 0),
        2
    ) as contract_pass_rate_pct,
    coalesce(cs.avg_bs_diff_pct, 0.0) as avg_bs_diff_pct,
    coalesce(cs.max_bs_diff_pct, 0.0) as max_bs_diff_pct,
    cs.latest_filed_date,
    c.accounting_quality_tier as quality_tier,
    case
        when coalesce(cs.clean_filings, 0) = 0 then 'NO_DATA'
        when coalesce(qs.quarantined_filings, 0) = 0 then 'HEALTHY'
        when (
            100.0 * coalesce(cs.clean_filings, 0)
            / nullif(coalesce(cs.clean_filings, 0) + coalesce(qs.quarantined_filings, 0), 0)
        ) >= 90.0 then 'HEALTHY'
        else 'DEGRADED'
    end as sla_status
from {{ ref('dim_company') }} c
left join clean_stats cs on c.ticker = cs.ticker
left join quarantine_stats qs on c.ticker = qs.ticker
order by c.market, c.ticker
