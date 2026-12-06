-- One row per unblocked shot attempt (shot on goal, goal, missed shot).
-- Blocked shots are left out: their coordinates mark the block, not the shot.
--
-- NHL rink coordinates: x runs -100 to 100, the nets sit at x = -89 and x = 89.
-- homeTeamDefendingSide says which net the home team defends this period.

with shots as (
    select p.*, g.home_team_id, g.away_team_id, g.season, g.game_date
    from {{ ref('stg_plays') }} p
    join {{ ref('stg_games') }} g using (game_id)
    where p.event_type in ('shot-on-goal', 'goal', 'missed-shot')
      and p.x_coord is not null
      and p.y_coord is not null
),

with_target as (
    select
        *,
        case
            when (event_owner_team_id = home_team_id and home_team_defending_side = 'left')
              or (event_owner_team_id = away_team_id and home_team_defending_side = 'right')
            then 89 else -89
        end as target_net_x
    from shots
)

select
    play_id,
    game_id,
    season,
    game_date,
    period_number,
    time_in_period,
    situation_code,
    event_owner_team_id as shooting_team_id,
    shooter_id,
    goalie_in_net_id,
    shot_type,
    x_coord,
    y_coord,
    sqrt(power(target_net_x - x_coord, 2) + power(y_coord, 2)) as shot_distance_ft,
    degrees(atan2(abs(y_coord), abs(target_net_x - x_coord))) as shot_angle_deg,
    case when event_type = 'goal' then 1 else 0 end as is_goal
from with_target
