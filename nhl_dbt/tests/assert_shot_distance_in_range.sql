-- Fails if any shot is impossibly far from the net (the rink is 200 ft long).
-- If this fails, the target-net logic or the raw coordinates are wrong.
select play_id, shot_distance_ft
from {{ ref('fct_shots') }}
where shot_distance_ft < 0 or shot_distance_ft > 200
