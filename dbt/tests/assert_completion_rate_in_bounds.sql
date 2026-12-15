select * from {{ ref('mart_site_daily') }}
where completion_rate < 0 or completion_rate > 1
