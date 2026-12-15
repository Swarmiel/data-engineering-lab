with ranked as (
    select
        *,
        row_number() over (partition by event_id order by _loaded_at, _batch_id) as _rn
    from {{ source('raw', 'intervention_events') }}
)
select
    event_id, intervention_id, site_id, event_type,
    event_ts, planned_date, minutes, cost_eur, reason,
    _batch_id, _loaded_at
from ranked
where _rn = 1
