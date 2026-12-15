-- Grain: site x planned_date. Metric definitions are documented in _marts.yml.
select
    site_id, site_name, region, planned_date,
    count(*)                                              as n_interventions,
    count(case when status = 'completed' then 1 end)      as n_completed,
    count(case when status = 'cancelled' then 1 end)      as n_cancelled,
    count(case when status in ('planned','overdue') then 1 end) as n_open,
    sum(actual_minutes)                                   as completed_minutes,
    sum(actual_cost_eur)                                  as completed_cost_eur,
    -- completion_rate: completed / (all interventions that were not cancelled)
    count(case when status = 'completed' then 1 end) * 1.0
      / nullif(count(*) - count(case when status = 'cancelled' then 1 end), 0) as completion_rate
from {{ ref('fct_interventions') }}
group by 1, 2, 3, 4
