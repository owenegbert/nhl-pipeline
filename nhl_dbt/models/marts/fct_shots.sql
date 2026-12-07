-- One row per unblocked shot attempt (shot on goal, goal, missed shot).
-- Blocked shots are left out: their coordinates mark the block, not the shot.
--
-- NHL rink coordinates: x runs -100 to 100, the nets sit at x = -89 and x = 89.
-- homeTeamDefendingSide says which net the home team defends this period.
-- situation_code digits: away goalie in net, away skaters, home skaters, home goalie in net.

with shots as (
    select p.*, g.home_team_id, g.away_team_id, g.season, g.game_type, g.game_date
    from {{ ref('stg_plays') }} p
    join {{ ref('stg_games') }} g using (game_id)
    where p.event_type in ('shot-on-goal', 'goal', 'missed-shot')
      and p.x_coord is not null
      and p.y_coord is not null
      and p.period_type <> 'SO'   -- shootout attempts are not real shots or goals
),

with_context as (
    select
        *,
        event_owner_team_id = home_team_id as is_home_shot,
        case
            when (event_owner_team_id = home_team_id and home_team_defending_side = 'left')
              or (event_owner_team_id = away_team_id and home_team_defending_side = 'right')
            then 89 else -89
        end as target_net_x,
        try_cast(substr(situation_code, 1, 1) as integer) as away_goalie_in,
        try_cast(substr(situation_code, 2, 1) as integer) as away_skaters,
        try_cast(substr(situation_code, 3, 1) as integer) as home_skaters,
        try_cast(substr(situation_code, 4, 1) as integer) as home_goalie_in
    from shots
),

with_strength as (
    select
        *,
        case when is_home_shot then home_skaters else away_skaters end as own_skaters,
        case when is_home_shot then away_skaters else home_skaters end as opp_skaters,
        case when is_home_shot then away_goalie_in else home_goalie_in end as opp_goalie_in
    from with_context
)

select
    play_id,
    game_id,
    season,
    game_type,
    game_date,
    period_number,
    time_in_period,
    event_type,
    situation_code,
    case
        when opp_goalie_in = 0 then 'empty_net'
        when own_skaters > opp_skaters then 'power_play'
        when own_skaters < opp_skaters then 'shorthanded'
        when own_skaters = 5 and opp_skaters = 5 then '5v5'
        when own_skaters is null then 'unknown'
        else 'other_even'
    end as strength_state,
    event_owner_team_id as shooting_team_id,
    shooter_id,
    goalie_in_net_id,
    shot_type,
    x_coord,
    y_coord,
    sqrt(power(target_net_x - x_coord, 2) + power(y_coord, 2)) as shot_distance_ft,
    degrees(atan2(abs(y_coord), abs(target_net_x - x_coord))) as shot_angle_deg,
    case when event_type = 'goal' then 1 else 0 end as is_goal
from with_strength