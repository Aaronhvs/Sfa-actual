from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from sfa.domain.season_scope import AwardPeriodScope

CHAMPIONS_LEAGUE_NAME = "Champions League"


@dataclass(frozen=True)
class LiveBonusPolicy:
    """In-season bonuses. Leadership is an advance on the title, never an extra on top of it."""

    first_season: str = "2026"
    league_matchday_points: int = 250
    champions_matchday_points: tuple[int, ...] = (400, 250, 150)
    # Share of an individual award its current leader holds until the award is decided.
    live_honor_ratio: float = 0.5
    season_lead_points: int = 700
    season_lead_cap: int = 2100
    # What the squad keeps of its leadership points when another team wins the league.
    lost_title_ratio: float = 0.5


@dataclass(frozen=True)
class MatchdayStanding:
    competition_id: int
    competition_name: str
    season: str
    matchday: int
    position: int
    team_id: int
    points: int


@dataclass(frozen=True)
class MatchdayMinutes:
    competition_id: int
    season: str
    matchday: int
    team_id: int
    player_id: int
    minutes: int


@dataclass(frozen=True)
class SeasonLeader:
    player_id: int
    metric: str
    value: float


@runtime_checkable
class LiveBonusRepositoryPort(Protocol):
    async def get_top_standings(self, scope: AwardPeriodScope) -> list[MatchdayStanding]:
        """Top three of every stored matchday, domestic leagues and Champions League only."""
        ...

    async def get_matchday_minutes(self, scope: AwardPeriodScope) -> list[MatchdayMinutes]: ...

    async def get_league_champions(self, scope: AwardPeriodScope) -> dict[tuple[str, int], int]:
        """(season, competition_id) -> champion team, once the title has been awarded."""
        ...

    async def get_season_leaders(
        self, scope: AwardPeriodScope, rules_version_id: int
    ) -> list[SeasonLeader]:
        """Players ranked first across the whole season in each profile metric."""
        ...
