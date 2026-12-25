-- Staging view: Silver Bitemporal Financial Facts enriched with live USD/VND FX normalization.
-- Preserves EVERY distinct (ticker, period_type, fiscal_period_end, filed_date, accession_number)
-- so downstream marts can construct both As-Restated views and Bitemporal Restatement Audits.

with latest_fx as (
    select
        coalesce(
            (
                select rate
                from {{ source('raw_iceberg', 'fx_rates_daily') }}
                order by rate_date desc, ingested_at_utc desc
                limit 1
            ),
            25450.0
        ) as usd_vnd_rate
),

facts as (
    select
        f.fact_id,
        f.source,
        f.ticker,
        f.company_name,
        f.market,
        f.entity_type,
        f.currency,
        f.accounting_standard,
        f.fiscal_year,
        f.fiscal_period,
        f.period_type,
        f.fiscal_period_end,
        f.filed_date,
        f.form_type,
        f.accession_number,
        f.is_restatement_filing,
        f.revenue,
        f.cost_of_revenue,
        f.gross_profit,
        f.operating_income,
        f.net_income,
        f.eps,
        f.total_assets,
        f.total_liabilities,
        f.stockholders_equity,
        f.cash_and_equivalents,
        f.short_term_debt,
        f.long_term_debt,
        f.operating_cash_flow,
        f.capex,
        f.free_cash_flow,
        f.balance_sheet_diff_pct,
        f.ingested_at_utc,
        f.batch_id,
        fx.usd_vnd_rate
    from {{ source('raw_iceberg', 'silver_financial_facts') }} f
    cross join latest_fx fx
)

select
    *,
    -- Cross-market USD normalization (in USD Millions) for apples-to-apples US vs VN30 comparison
    round(
        case
            when currency = 'USD' then revenue / 1e6
            else (revenue / usd_vnd_rate) / 1e6
        end,
        2
    ) as revenue_usd_m,
    round(
        case
            when currency = 'USD' then net_income / 1e6
            else (net_income / usd_vnd_rate) / 1e6
        end,
        2
    ) as net_income_usd_m,
    round(
        case
            when currency = 'USD' then total_assets / 1e6
            else (total_assets / usd_vnd_rate) / 1e6
        end,
        2
    ) as total_assets_usd_m,
    round(
        case
            when currency = 'USD' then stockholders_equity / 1e6
            else (stockholders_equity / usd_vnd_rate) / 1e6
        end,
        2
    ) as stockholders_equity_usd_m,
    round(
        case
            when currency = 'USD' then free_cash_flow / 1e6
            else (free_cash_flow / usd_vnd_rate) / 1e6
        end,
        2
    ) as free_cash_flow_usd_m,
    -- Native VND scale (VND Billions) for intuitive Vietnamese investor display
    round(
        case
            when currency = 'VND' then revenue / 1e9
            else (revenue * usd_vnd_rate) / 1e9
        end,
        1
    ) as revenue_vnd_bn,
    round(
        case
            when currency = 'VND' then net_income / 1e9
            else (net_income * usd_vnd_rate) / 1e9
        end,
        1
    ) as net_income_vnd_bn
from facts
