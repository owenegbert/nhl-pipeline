-- Fails if any player has more than one row for the same game.
select game_id, player_id, count(*) as row_count
from {{ ref('fct_player_game') }}
group by 1, 2
having count(*) > 1