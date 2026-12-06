select
    game_id,
    season,
    game_type,
    cast(game_date as date) as game_date,
    home_team_id,
    home_team_abbrev,
    home_score,
    away_team_id,
    away_team_abbrev,
    away_score
from {{ source('raw', 'games') }}
