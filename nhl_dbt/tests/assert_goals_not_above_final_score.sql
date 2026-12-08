-- No team can have more goals in fct_shots than its final score.
-- Fewer is fine: a few goals arrive without coordinates and are dropped,
-- and a shootout winner gets +1 on the scoreboard with no goal event here.
with team_goals as (
    select game_id, shooting_team_id, sum(is_goal) as goals
    from {{ ref('fct_shots') }}
    group by game_id, shooting_team_id
)

select
    t.game_id,
    t.shooting_team_id,
    t.goals,
    case when t.shooting_team_id = g.home_team_id then g.home_score else g.away_score end as final_score
from team_goals t
join {{ ref('stg_games') }} g on g.game_id = t.game_id
where t.goals > case when t.shooting_team_id = g.home_team_id then g.home_score else g.away_score end