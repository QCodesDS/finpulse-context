-- Gold Mart: Bitemporal Accounting Restatement Audit (As-Reported vs As-Restated).
-- Detects every material numerical revision (>= 0.1%) across filings for the same fiscal period,
-- preserving both initial and restated accession numbers & filing dates for grounded AI citations.

with unpivoted as (
    select
        ticker, company_name, market, currency, period_type, fiscal_year, fiscal_period,
        fiscal_period_end, filed_date, form_type, accession_number,
        'revenue' as metric_name, revenue as metric_value
    from {{ ref('stg_financial_facts') }}
    where revenue is not null

    union all

    select
        ticker, company_name, market, currency, period_type, fiscal_year, fiscal_period,
        fiscal_period_end, filed_date, form_type, accession_number,
        'net_income' as metric_name, net_income as metric_value
    from {{ ref('stg_financial_facts') }}
    where net_income is not null

    union all

    select
        ticker, company_name, market, currency, period_type, fiscal_year, fiscal_period,
        fiscal_period_end, filed_date, form_type, accession_number,
        'total_assets' as metric_name, total_assets as metric_value
    from {{ ref('stg_financial_facts') }}
    where total_assets is not null

    union all

    select
        ticker, company_name, market, currency, period_type, fiscal_year, fiscal_period,
        fiscal_period_end, filed_date, form_type, accession_number,
        'stockholders_equity' as metric_name, stockholders_equity as metric_value
    from {{ ref('stg_financial_facts') }}
    where stockholders_equity is not null

    union all

    select
        ticker, company_name, market, currency, period_type, fiscal_year, fiscal_period,
        fiscal_period_end, filed_date, form_type, accession_number,
        'operating_cash_flow' as metric_name, operating_cash_flow as metric_value
    from {{ ref('stg_financial_facts') }}
    where operating_cash_flow is not null
),

ranked as (
    select
        *,
        row_number() over (
            partition by ticker, period_type, fiscal_period_end, metric_name
            order by filed_date asc, accession_number asc
        ) as rn_first,
        row_number() over (
            partition by ticker, period_type, fiscal_period_end, metric_name
            order by filed_date desc, accession_number desc
        ) as rn_last
    from unpivoted
),

first_reported as (
    select * from ranked where rn_first = 1
),

latest_restated as (
    select * from ranked where rn_last = 1
),

diffs as (
    select
        f.ticker || '|' || f.period_type || '|' || cast(f.fiscal_period_end as varchar)
            || '|' || f.metric_name as audit_id,
        f.ticker,
        f.company_name,
        f.market,
        f.currency,
        f.period_type,
        f.fiscal_year,
        f.fiscal_period,
        f.fiscal_period_end,
        f.metric_name,
        f.filed_date as initial_filed_date,
        f.form_type as initial_form_type,
        f.accession_number as initial_accession_number,
        f.metric_value as as_reported_value,
        l.filed_date as restated_filed_date,
        l.form_type as restated_form_type,
        l.accession_number as restated_accession_number,
        l.metric_value as as_restated_value,
        (l.metric_value - f.metric_value) as delta_value,
        round(
            100.0 * (l.metric_value - f.metric_value) / nullif(abs(f.metric_value), 0.0),
            2
        ) as delta_pct,
        datediff('day', f.filed_date, l.filed_date) as days_to_restatement
    from first_reported f
    inner join latest_restated l
        on f.ticker = l.ticker
       and f.period_type = l.period_type
       and f.fiscal_period_end = l.fiscal_period_end
       and f.metric_name = l.metric_name
    where l.filed_date > f.filed_date
      and abs(f.metric_value) > 0
)

select
    *,
    case
        when abs(delta_pct) >= 5.0 then 'MATERIAL'
        when abs(delta_pct) >= 1.0 then 'MODERATE'
        else 'MINOR'
    end as severity
from diffs
where abs(delta_pct) >= 0.1
order by restated_filed_date desc, abs(delta_pct) desc
