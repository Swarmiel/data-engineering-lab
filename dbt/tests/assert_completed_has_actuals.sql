-- returns violating rows: a completed intervention must carry actual minutes and cost
select intervention_id from {{ ref('fct_interventions') }}
where status = 'completed' and (actual_minutes is null or actual_cost_eur is null)
