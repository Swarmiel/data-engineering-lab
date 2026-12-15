{{ config(materialized='incremental', unique_key='intervention_id', incremental_strategy='merge') }}

select
    s.*,
    st.site_name,
    st.region
from {{ ref('int_intervention_state') }} s
join {{ ref('stg_sites') }} st using (site_id)
{% if is_incremental() %}
where s.last_ingested_at > (select max(last_ingested_at) from {{ this }})
{% endif %}
