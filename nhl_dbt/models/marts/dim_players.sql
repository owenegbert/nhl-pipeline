-- One row per player who appeared on a game roster.

select
    player_id,
    first_name,
    last_name,
    first_name || ' ' || last_name as full_name,
    position_code,
    case
        when position_code = 'G' then 'Goalie'
        when position_code = 'D' then 'Defense'
        else 'Forward'
    end as position_group,
    latest_team_id
from {{ ref('stg_players') }}