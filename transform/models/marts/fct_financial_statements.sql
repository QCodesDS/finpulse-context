-- Gold Fact: Authoritative As-Restated Financial Statements per (ticker, period_type, fiscal_period_end).
-- Uses per-metric latest-non-null (arg_max by filed_date) so comparative 10-K Income Statement
-- filings never wipe out Balance Sheet metrics from the prior year's authoritative filing.

with base as (
    select * from {{ ref('stg_financial_facts') }}
),

restated_flags as (
    select
        ticker,
        period_type,
        fiscal_period_end,
        count(distinct accession_number) as filing_versions_count,
        min(filed_date) as first_filed_date,
        max(filed_date) as latest_filed_date,
        bool_or(is_restatement_filing) as has_amended_form
    from base
    group by ticker, period_type, fiscal_period_end
),

authoritative as (
    select
        b.ticker,
        b.period_type,
        b.fiscal_period_end,
        arg_max(b.fact_id, (b.filed_date, b.accession_number)) as latest_fact_id,
        arg_max(b.source, (b.filed_date, b.accession_number)) as source,
        arg_max(b.company_name, (b.filed_date, b.accession_number)) as company_name,
        arg_max(b.market, (b.filed_date, b.accession_number)) as market,
        arg_max(b.entity_type, (b.filed_date, b.accession_number)) as entity_type,
        arg_max(b.currency, (b.filed_date, b.accession_number)) as currency,
        arg_max(b.accounting_standard, (b.filed_date, b.accession_number)) as accounting_standard,
        arg_max(b.fiscal_year, (b.filed_date, b.accession_number)) as fiscal_year,
        arg_max(b.fiscal_period, (b.filed_date, b.accession_number)) as fiscal_period,
        arg_max(b.form_type, (b.filed_date, b.accession_number)) as latest_form_type,
        arg_max(b.accession_number, (b.filed_date, b.accession_number)) as latest_accession_number,
        max(b.usd_vnd_rate) as usd_vnd_rate,

        -- Per-metric latest non-null authoritative values (as-restated)
        arg_max(b.revenue, (b.filed_date, b.accession_number))
            filter (where b.revenue is not null) as revenue,
        arg_max(b.cost_of_revenue, (b.filed_date, b.accession_number))
            filter (where b.cost_of_revenue is not null) as cost_of_revenue,
        arg_max(b.gross_profit, (b.filed_date, b.accession_number))
            filter (where b.gross_profit is not null) as gross_profit,
        arg_max(b.operating_income, (b.filed_date, b.accession_number))
            filter (where b.operating_income is not null) as operating_income,
        arg_max(b.net_income, (b.filed_date, b.accession_number))
            filter (where b.net_income is not null) as net_income,
        arg_max(b.eps, (b.filed_date, b.accession_number))
            filter (where b.eps is not null) as eps,
        arg_max(b.total_assets, (b.filed_date, b.accession_number))
            filter (where b.total_assets is not null) as total_assets,
        arg_max(b.total_liabilities, (b.filed_date, b.accession_number))
            filter (where b.total_liabilities is not null) as total_liabilities,
        arg_max(b.stockholders_equity, (b.filed_date, b.accession_number))
            filter (where b.stockholders_equity is not null) as stockholders_equity,
        arg_max(b.cash_and_equivalents, (b.filed_date, b.accession_number))
            filter (where b.cash_and_equivalents is not null) as cash_and_equivalents,
        arg_max(b.short_term_debt, (b.filed_date, b.accession_number))
            filter (where b.short_term_debt is not null) as short_term_debt,
        arg_max(b.long_term_debt, (b.filed_date, b.accession_number))
            filter (where b.long_term_debt is not null) as long_term_debt,
        arg_max(b.operating_cash_flow, (b.filed_date, b.accession_number))
            filter (where b.operating_cash_flow is not null) as operating_cash_flow,
        arg_max(b.capex, (b.filed_date, b.accession_number))
            filter (where b.capex is not null) as capex,
        arg_max(b.free_cash_flow, (b.filed_date, b.accession_number))
            filter (where b.free_cash_flow is not null) as free_cash_flow,
        arg_max(b.balance_sheet_diff_pct, (b.filed_date, b.accession_number))
            filter (where b.balance_sheet_diff_pct is not null) as balance_sheet_diff_pct
    from base b
    group by b.ticker, b.period_type, b.fiscal_period_end
)

select
    a.ticker || '|' || a.period_type || '|' || cast(a.fiscal_period_end as varchar) as statement_key,
    a.*,
    rf.filing_versions_count,
    rf.first_filed_date,
    rf.latest_filed_date,
    (rf.filing_versions_count > 1 or rf.has_amended_form) as has_multiple_filings,
    -- Cross-market normalized USD (Millions) & VND (Billions)
    round(
        case when a.currency = 'USD' then a.revenue / 1e6 else (a.revenue / a.usd_vnd_rate) / 1e6 end,
        2
    ) as revenue_usd_m,
    round(
        case when a.currency = 'USD' then a.net_income / 1e6 else (a.net_income / a.usd_vnd_rate) / 1e6 end,
        2
    ) as net_income_usd_m,
    round(
        case when a.currency = 'USD' then a.total_assets / 1e6 else (a.total_assets / a.usd_vnd_rate) / 1e6 end,
        2
    ) as total_assets_usd_m,
    round(
        case when a.currency = 'USD' then a.stockholders_equity / 1e6 else (a.stockholders_equity / a.usd_vnd_rate) / 1e6 end,
        2
    ) as stockholders_equity_usd_m,
    round(
        case when a.currency = 'USD' then a.free_cash_flow / 1e6 else (a.free_cash_flow / a.usd_vnd_rate) / 1e6 end,
        2
    ) as free_cash_flow_usd_m,
    round(
        case when a.currency = 'VND' then a.revenue / 1e9 else (a.revenue * a.usd_vnd_rate) / 1e9 end,
        1
    ) as revenue_vnd_bn,
    round(
        case when a.currency = 'VND' then a.net_income / 1e9 else (a.net_income * a.usd_vnd_rate) / 1e9 end,
        1
    ) as net_income_vnd_bn
from authoritative a
inner join restated_flags rf
    on a.ticker = rf.ticker
   and a.period_type = rf.period_type
   and a.fiscal_period_end = rf.fiscal_period_end
