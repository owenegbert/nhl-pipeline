-- A shot can't happen after its period ends. Periods are at most 20:00
-- (regulation and playoff overtime; regular-season overtime is shorter).
select play_id, period_number, time_in_period
from {{ ref('fct_shots') }}
where cast(split_part(time_in_period, ':', 1) as integer) * 60
    + cast(split_part(time_in_period, ':', 2) as integer) > 1200