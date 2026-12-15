-- Folds the event log into ONE row per intervention (current state).
-- Business rules live here: latest outcome by business time wins; a correction revises a completion.
with ev as (select * from {{ ref('stg_intervention_events') }}),

planned as (
    select intervention_id, site_id, planned_date,
           minutes as planned_minutes, cost_eur as planned_cost_eur
    from ev where event_type = 'planned'
),

last_outcome as (
    select intervention_id, event_type as outcome_type, event_ts as outcome_ts,
           minutes as outcome_minutes, cost_eur as outcome_cost_eur, reason as cancel_reason
    from ev
    where event_type in ('completed', 'cancelled')
    qualify row_number() over (partition by intervention_id order by event_ts desc, _loaded_at desc) = 1
),

last_fix as (
    select intervention_id, minutes as fix_minutes, cost_eur as fix_cost_eur
    from ev
    where event_type = 'corrected'
    qualify row_number() over (partition by intervention_id order by event_ts desc, _loaded_at desc) = 1
),

touched as (
    select intervention_id, max(_loaded_at) as last_ingested_at, count(*) as n_events
    from ev group by intervention_id
)

select
    p.intervention_id, p.site_id, p.planned_date, p.planned_minutes, p.planned_cost_eur,
    case
        when o.outcome_type is not null then o.outcome_type
        when p.planned_date < cast('{{ var("as_of_date") }}' as date) then 'overdue'
        else 'planned'
    end as status,
    o.outcome_ts,
    o.cancel_reason,
    case when o.outcome_type = 'completed' then coalesce(f.fix_minutes,  o.outcome_minutes) end as actual_minutes,
    case when o.outcome_type = 'completed' then coalesce(f.fix_cost_eur, o.outcome_cost_eur) end as actual_cost_eur,
    (f.intervention_id is not null) as was_corrected,
    t.n_events,
    t.last_ingested_at
from planned p
left join last_outcome o using (intervention_id)
left join last_fix f using (intervention_id)
join touched t using (intervention_id)
