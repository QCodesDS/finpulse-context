{% snapshot snap_dim_company %}

{{
    config(
        target_schema='snapshots',
        unique_key='ticker',
        strategy='check',
        check_cols=[
            'company_name',
            'sector',
            'accounting_standard',
            'accounting_quality_tier',
            'latest_period_end',
            'latest_filed_date'
        ]
    )
}}

select * from {{ ref('stg_company_status') }}

{% endsnapshot %}
