-- Every finished game should have plenty of unblocked shot attempts.
-- A full NHL game has far more than 40, so a low count almost always
-- means the play-by-play download was incomplete.
select
    g.game_id,
    count(s.play_id) as shot_attempts
from {{ ref('stg_games') }} g
left join {{ ref('fct_shots') }} s on s.game_id = g.game_id
group by g.game_id
having count(s.play_id) < 40