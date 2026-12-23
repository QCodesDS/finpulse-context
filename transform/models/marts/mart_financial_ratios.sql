-- Gold Mart: Standardized Financial Ratios & 0-100 Financial Health Score across US GAAP & VAS.

with annual_and_q as (
    select
        *,
        lag(revenue) over (
            partition by ticker, period_type, fiscal_period
            order by fiscal_period_end asc
        ) as prev_yoy_revenue,
        lag(net_income) over (
            partition by ticker, period_type, fiscal_period
            order by fiscal_period_end asc
        ) as prev_yoy_net_income
    from {{ ref('fct_financial_statements') }}
),

ratios as (
    select
        statement_key,
        ticker,
        company_name,
        market,
        entity_type,
        currency,
        accounting_standard,
        period_type,
        fiscal_year,
        fiscal_period,
        fiscal_period_end,
        latest_filed_date,
        latest_accession_number,
        filing_versions_count,
        revenue,
        net_income,
        total_assets,
        total_liabilities,
        stockholders_equity,
        operating_cash_flow,
        free_cash_flow,
        revenue_usd_m,
        net_income_usd_m,
        total_assets_usd_m,
        stockholders_equity_usd_m,
        free_cash_flow_usd_m,
        revenue_vnd_bn,
        net_income_vnd_bn,
        -- YoY Growth Rates
        round(
            case
                when prev_yoy_revenue is not null and abs(prev_yoy_revenue) > 0
                    then 100.0 * (revenue - prev_yoy_revenue) / abs(prev_yoy_revenue)
                else null
            end,
            2
        ) as revenue_yoy_growth_pct,
        round(
            case
                when prev_yoy_net_income is not null and abs(prev_yoy_net_income) > 0
                    then 100.0 * (net_income - prev_yoy_net_income) / abs(prev_yoy_net_income)
                else null
            end,
            2
        ) as net_income_yoy_growth_pct,
        -- Profitability Margins
        round(
            case when revenue is not null and revenue > 0 and gross_profit is not null
                then 100.0 * gross_profit / revenue
                else null
            end,
            2
        ) as gross_margin_pct,
        round(
            case when revenue is not null and revenue > 0 and operating_income is not null
                then 100.0 * operating_income / revenue
                else null
            end,
            2
        ) as operating_margin_pct,
        round(
            case when revenue is not null and revenue > 0 and net_income is not null
                then 100.0 * net_income / revenue
                else null
            end,
            2
        ) as net_margin_pct,
        -- Return Ratios (annualized for quarterly statements so ROE/ROA are always comparable)
        round(
            case when stockholders_equity is not null and stockholders_equity > 0 and net_income is not null
                then 100.0 * (net_income * case when period_type = 'QUARTERLY' then 4.0 else 1.0 end)
                    / stockholders_equity
                else null
            end,
            2
        ) as roe_pct,
        round(
            case when total_assets is not null and total_assets > 0 and net_income is not null
                then 100.0 * (net_income * case when period_type = 'QUARTERLY' then 4.0 else 1.0 end)
                    / total_assets
                else null
            end,
            2
        ) as roa_pct,
        -- Leverage & Cash Flow Quality
        round(
            case when stockholders_equity is not null and stockholders_equity > 0 and total_liabilities is not null
                then total_liabilities / stockholders_equity
                else null
            end,
            2
        ) as debt_to_equity,
        round(
            case when revenue is not null and revenue > 0 and free_cash_flow is not null
                then 100.0 * free_cash_flow / revenue
                else null
            end,
            2
        ) as fcf_margin_pct
    from annual_and_q
),

scored as (
    select
        *,
        -- Transparent 0-100 Financial Health Score (Growth 25 + Profitability 30 + Balance Sheet 25 + Cash 20)
        cast(
            round(
                greatest(
                    0.0,
                    least(
                        100.0,
                        -- 1. Growth pillar (0..25)
                        case
                            when revenue_yoy_growth_pct is null then 12.0
                            when revenue_yoy_growth_pct >= 20.0 then 25.0
                            when revenue_yoy_growth_pct >= 10.0 then 20.0
                            when revenue_yoy_growth_pct >= 3.0 then 15.0
                            when revenue_yoy_growth_pct >= 0.0 then 10.0
                            else 4.0
                        end
                        -- 2. Profitability & ROE pillar (0..30)
                        + case
                            when roe_pct is null then 15.0
                            when roe_pct >= 20.0 then 30.0
                            when roe_pct >= 15.0 then 25.0
                            when roe_pct >= 10.0 then 19.0
                            when roe_pct >= 5.0 then 12.0
                            else 5.0
                        end
                        -- 3. Leverage / Capital adequacy pillar (0..25, bank-calibrated!)
                        + case
                            when entity_type = 'BANK' then
                                case
                                    when roa_pct >= 1.5 then 23.0
                                    when roa_pct >= 1.0 then 19.0
                                    when roa_pct >= 0.6 then 14.0
                                    else 8.0
                                end
                            else
                                case
                                    when debt_to_equity is null then 13.0
                                    when debt_to_equity <= 0.8 then 25.0
                                    when debt_to_equity <= 1.8 then 20.0
                                    when debt_to_equity <= 3.0 then 14.0
                                    else 8.0
                                end
                        end
                        -- 4. Free Cash Flow / Net Margin quality pillar (0..20)
                        + case
                            when entity_type = 'BANK' then
                                case
                                    when net_margin_pct >= 30.0 then 20.0
                                    when net_margin_pct >= 20.0 then 16.0
                                    when net_margin_pct >= 10.0 then 12.0
                                    else 7.0
                                end
                            else
                                case
                                    when fcf_margin_pct is null then 10.0
                                    when fcf_margin_pct >= 15.0 then 20.0
                                    when fcf_margin_pct >= 8.0 then 16.0
                                    when fcf_margin_pct >= 0.0 then 11.0
                                    else 4.0
                                end
                        end
                    )
                )
            ) as integer
        ) as financial_health_score
    from ratios
)

select
    *,
    case
        when financial_health_score >= 80 then 'STRONG'
        when financial_health_score >= 65 then 'SOLID'
        when financial_health_score >= 45 then 'WATCH'
        else 'WEAK'
    end as health_grade
from scored
