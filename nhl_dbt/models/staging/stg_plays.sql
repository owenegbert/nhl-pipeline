select
    cast(game_id as varchar) || '-' || cast(event_id as varchar) as play_id,
    game_id,
    event_id,
    sort_order,
    type_desc_key as event_type,
    period_number,
    period_type,
    time_in_period,
    situation_code,
    home_team_defending_side,
    cast(event_owner_team_id as bigint) as event_owner_team_id,
    x_coord,
    y_coord,
    zone_code,
    shot_type,
    cast(coalesce(shooting_player_id, scoring_player_id) as bigint) as shooter_id,
    cast(goalie_in_net_id as bigint) as goalie_in_net_id
from {{ source('raw', 'plays') }}
