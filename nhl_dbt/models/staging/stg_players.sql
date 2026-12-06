-- One row per player: the most recent game's roster entry wins
select
    player_id,
    first_name,
    last_name,
    position_code,
    team_id as latest_team_id
from {{ source('raw', 'roster_spots') }}
qualify row_number() over (partition by player_id order by game_id desc) = 1
