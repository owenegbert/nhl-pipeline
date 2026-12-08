-- One row per player per game: their unblocked shot attempts, shots on goal and goals.

select
    s.game_id,
    s.game_date,
    s.season,
    s.game_type,
    s.shooter_id as player_id,
    p.first_name || ' ' || p.last_name as player_name,
    s.shooting_team_id as team_id,
    count(*) as shot_attempts,
    sum(case when s.event_type in ('shot-on-goal', 'goal') then 1 else 0 end) as shots_on_goal,
    sum(s.is_goal) as goals,
    round(avg(s.shot_distance_ft), 1) as avg_shot_distance_ft
from {{ ref('fct_shots') }} s
left join {{ ref('stg_players') }} p on p.player_id = s.shooter_id
group by all