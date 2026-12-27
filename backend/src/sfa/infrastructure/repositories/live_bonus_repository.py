from __future__ import annotations

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sfa.domain.live_bonuses import (
    CHAMPIONS_LEAGUE_NAME,
    LiveBonusRepositoryPort,
    MatchdayMinutes,
    MatchdayStanding,
    SeasonLeader,
)
from sfa.domain.player_leads import PlayerLeadsCalculator, PlayerLeadsRepositoryProtocol
from sfa.domain.season_scope import AwardPeriodScope
from sfa.infrastructure.models.competition_achievements.models import CompetitionAchievementModel
from sfa.infrastructure.models.competitions.models import Competition
from sfa.infrastructure.models.fixtures.models import Fixture
from sfa.infrastructure.models.player_stats.models import PlayerStats
from sfa.infrastructure.models.standings.models import StandingSnapshot

_LEAGUES = ("La Liga", "Premier League", "Serie A", "Bundesliga", "Ligue 1")


def _in_scope(model, scope: AwardPeriodScope):
    return or_(*[
        and_(model.season == source.season, model.competition_id.in_(source.competition_ids))
        for source in scope.sources
    ])


class LiveBonusRepository(LiveBonusRepositoryPort):
    def __init__(
        self, session: AsyncSession, leads_repo: PlayerLeadsRepositoryProtocol, calculator: PlayerLeadsCalculator,
    ) -> None:
        self._session = session
        self._leads_repo = leads_repo
        self._calculator = calculator

    async def get_top_standings(self, scope: AwardPeriodScope) -> list[MatchdayStanding]:
        rows = (await self._session.execute(
            select(
                StandingSnapshot.competition_id, Competition.name, StandingSnapshot.season,
                StandingSnapshot.matchday, StandingSnapshot.position,
                StandingSnapshot.team_id, StandingSnapshot.points,
            )
            .join(Competition, Competition.id == StandingSnapshot.competition_id)
            .where(
                _in_scope(StandingSnapshot, scope),
                StandingSnapshot.position <= 3,
                Competition.name.in_((*_LEAGUES, CHAMPIONS_LEAGUE_NAME)),
            )
        )).all()
        return [MatchdayStanding(*row) for row in rows]

    async def get_matchday_minutes(self, scope: AwardPeriodScope) -> list[MatchdayMinutes]:
        rows = (await self._session.execute(
            select(
                Fixture.competition_id, Fixture.season, Fixture.matchday,
                PlayerStats.team_id, PlayerStats.player_id, func.sum(PlayerStats.minutes),
            )
            .join(Fixture, Fixture.id == PlayerStats.fixture_id)
            .join(Competition, Competition.id == Fixture.competition_id)
            .where(
                _in_scope(Fixture, scope),
                Fixture.matchday.is_not(None),
                PlayerStats.minutes > 0,
                or_(
                    and_(Competition.name.in_(_LEAGUES), Fixture.stage == "regular"),
                    and_(Competition.name == CHAMPIONS_LEAGUE_NAME, Fixture.stage == "group"),
                ),
            )
            .group_by(
                Fixture.competition_id, Fixture.season, Fixture.matchday,
                PlayerStats.team_id, PlayerStats.player_id,
            )
        )).all()
        return [MatchdayMinutes(*row) for row in rows]

    async def get_league_champions(self, scope: AwardPeriodScope) -> dict[tuple[str, int], int]:
        rows = (await self._session.execute(
            select(
                CompetitionAchievementModel.season,
                CompetitionAchievementModel.competition_id,
                CompetitionAchievementModel.team_id,
            ).where(
                _in_scope(CompetitionAchievementModel, scope),
                CompetitionAchievementModel.phase == "champion",
            )
        )).all()
        return {(str(season), int(competition)): int(team) for season, competition, team in rows}

    async def get_season_leaders(
        self, scope: AwardPeriodScope, rules_version_id: int
    ) -> list[SeasonLeader]:
        snapshot = self._calculator.calculate(
            scope_key=scope.key,
            scope_kind=scope.kind,
            samples=await self._leads_repo.get_competition_samples(scope, rules_version_id),
            scope_positions=await self._leads_repo.get_scope_positions(scope),
            rules_version_id=rules_version_id,
            sfa_available=True,
        )
        return [
            SeasonLeader(player_id, getattr(lead.metric, "value", lead.metric), float(lead.value))
            for player_id, leads in snapshot.leads_by_player.items()
            for lead in leads
            if lead.rank == 1 and getattr(lead.group.kind, "value", lead.group.kind) == "scope"
        ]
