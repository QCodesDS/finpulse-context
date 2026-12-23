-- Gold Mart: Latest Full-Year Cross-Market Peer Comparison (US + VN30 normalized to USD & ratios).

with latest_annual as (
    select
        *,
        row_number() over (
            partition by ticker
            order by fiscal_period_end desc
        ) as rn
    from {{ ref('mart_financial_ratios') }}
    where period_type = 'ANNUAL'
      and revenue is not null
),

restatement_counts as (
    select
        ticker,
        count(*) as total_restatements,
        count(*) filter (where severity = 'MATERIAL') as material_restatements,
        max(restated_filed_date) as last_restatement_date
    from {{ ref('mart_restatement_audit') }}
    group by ticker
)

select
    c.ticker,
    c.company_name,
    c.company_name_vi,
    c.market,
    c.exchange,
    c.sector,
    c.sector_vi,
    c.entity_type,
    c.currency,
    c.accounting_standard,
    c.accounting_quality_tier,
    la.fiscal_year as latest_fiscal_year,
    la.fiscal_period_end as latest_period_end,
    la.latest_filed_date,
    la.latest_accession_number,
    la.revenue,
    la.net_income,
    la.total_assets,
    la.stockholders_equity,
    la.free_cash_flow,
    la.revenue_usd_m,
    la.net_income_usd_m,
    la.total_assets_usd_m,
    la.free_cash_flow_usd_m,
    la.revenue_vnd_bn,
    la.net_income_vnd_bn,
    la.revenue_yoy_growth_pct,
    la.net_income_yoy_growth_pct,
    la.gross_margin_pct,
    la.operating_margin_pct,
    la.net_margin_pct,
    la.roe_pct,
    la.roa_pct,
    la.debt_to_equity,
    la.fcf_margin_pct,
    la.financial_health_score,
    la.health_grade,
    coalesce(rc.total_restatements, 0) as total_restatements,
    coalesce(rc.material_restatements, 0) as material_restatements,
    rc.last_restatement_date,
    rank() over (
        partition by c.market
        order by la.financial_health_score desc, la.roe_pct desc nulls last
    ) as market_health_rank
from {{ ref('dim_company') }} c
inner join latest_annual la
    on c.ticker = la.ticker
   and la.rn = 1
left join restatement_counts rc
    on c.ticker = rc.ticker
order by c.market, market_health_rank, c.ticker
