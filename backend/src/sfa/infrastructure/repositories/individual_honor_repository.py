from __future__ import annotations

from dataclasses import asdict

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from sfa.domain.individual_honors import (
    HonorCandidateStats,
    HonorCompetitionDTO,
    IndividualHonor,
    IndividualHonorRepositoryPort,
    PlayerIndividualHonorDTO,
)
from sfa.domain.season_scope import AwardPeriodScope
from sfa.infrastructure.models.competitions.models import Competition
from sfa.infrastructure.models.fixtures.models import Fixture
from sfa.infrastructure.models.individual_honors.models import IndividualHonorModel
from sfa.infrastructure.models.player_stats.models import PlayerStats


# Postponed or suspended fixtures still have to be played, so they keep a competition open.
_CLOSED_STATUSES = ("FT", "AET", "PEN", "AWD", "WO", "CANC", "ABD")
# Teams with fewer regular home fixtures only joined for a relegation play-off.
_MIN_LEAGUE_HOME_FIXTURES = 10


def _scope_filter(scope: AwardPeriodScope):
    return or_(
        *[
            and_(
                Fixture.season == source.season,
                Fixture.competition_id.in_(source.competition_ids),
            )
            for source in scope.sources
        ]
    )


def _is_provisional(row: IndividualHonorModel) -> bool:
    return bool((row.calculation_details or {}).get("provisional"))


class IndividualHonorRepository(IndividualHonorRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_competitions_for_scope(
        self, scope: AwardPeriodScope
    ) -> list[HonorCompetitionDTO]:
        competition_ids = sorted({competition_id for _, competition_id in scope.pairs})
        rows = (
            await self._session.execute(
                select(Competition.id, Competition.name).where(
                    Competition.id.in_(competition_ids)
                )
            )
        ).all()
        names = {int(row[0]): str(row[1]) for row in rows}
        return [
            HonorCompetitionDTO(
                competition_id=competition_id,
                competition_name=names[competition_id],
                season=season,
            )
            for season, competition_id in sorted(scope.pairs)
            if competition_id in names
        ]

    async def get_finished_competitions(
        self, scope: AwardPeriodScope
    ) -> set[tuple[str, int]]:
        rows = (
            await self._session.execute(
                select(
                    Fixture.season,
                    Fixture.competition_id,
                    Fixture.stage,
                    Fixture.home_team_id,
                    func.count().label("total"),
                    func.count().filter(Fixture.status.in_(_CLOSED_STATUSES)).label("closed"),
                )
                .where(_scope_filter(scope))
                .group_by(
                    Fixture.season, Fixture.competition_id,
                    Fixture.stage, Fixture.home_team_id,
                )
            )
        ).mappings().all()
        grouped: dict[tuple[str, int], list] = {}
        for row in rows:
            grouped.setdefault((str(row["season"]), int(row["competition_id"])), []).append(row)
        finished: set[tuple[str, int]] = set()
        for pair, items in grouped.items():
            if any(item["closed"] < item["total"] for item in items):
                continue
            regular = [
                int(item["total"]) for item in items
                if item["stage"] == "regular" and item["total"] >= _MIN_LEAGUE_HOME_FIXTURES
            ]
            # A league needs its full double round-robin; any other competition needs its final.
            league_done = bool(regular) and sum(regular) >= len(regular) * (len(regular) - 1)
            if league_done or any(item["stage"] == "final" for item in items):
                finished.add(pair)
        return finished

    async def get_candidate_stats(
        self,
        scope: AwardPeriodScope,
        competition_id: int | None = None,
    ) -> list[HonorCandidateStats]:
        filters = [_scope_filter(scope)]
        if competition_id is not None:
            filters.append(Fixture.competition_id == competition_id)

        stmt = (
            select(
                PlayerStats.player_id,
                func.coalesce(func.sum(PlayerStats.goals), 0).label("goals"),
                func.coalesce(func.sum(PlayerStats.assists), 0).label("assists"),
                func.coalesce(func.sum(PlayerStats.minutes), 0).label("minutes"),
                func.coalesce(func.sum(PlayerStats.dribbles_won), 0).label("dribbles_won"),
                func.coalesce(func.sum(PlayerStats.dribbles_attempts), 0).label("dribbles_attempts"),
                func.coalesce(func.sum(PlayerStats.duels_won), 0).label("duels_won"),
                func.coalesce(func.sum(PlayerStats.duels_total), 0).label("duels_total"),
            )
            .join(Fixture, Fixture.id == PlayerStats.fixture_id)
            .where(*filters)
            .group_by(PlayerStats.player_id)
        )
        rows = (await self._session.execute(stmt)).mappings().all()
        return [
            HonorCandidateStats(
                player_id=int(row["player_id"]),
                goals=int(row["goals"]),
                assists=int(row["assists"]),
                minutes=int(row["minutes"]),
                dribbles_won=int(row["dribbles_won"]),
                dribbles_attempts=int(row["dribbles_attempts"]),
                duels_won=int(row["duels_won"]),
                duels_total=int(row["duels_total"]),
            )
            for row in rows
        ]

    async def replace_scope_honors(
        self,
        scope_key: str,
        rules_version_id: int,
        honors: list[IndividualHonor],
    ) -> None:
        await self._session.execute(
            delete(IndividualHonorModel).where(
                IndividualHonorModel.scope_key == scope_key,
                IndividualHonorModel.rules_version_id == rules_version_id,
                ~or_(*[
                    and_(IndividualHonorModel.context_key == honor.context_key,
                         IndividualHonorModel.honor_type == honor.honor_type.value)
                    for honor in honors
                ]) if honors else True,
            )
        )
        for honor in honors:
            values = asdict(honor)
            values.pop("id")
            values.update(scope_category=honor.scope_category.value, honor_type=honor.honor_type.value)
            await self._session.execute(pg_insert(IndividualHonorModel).values(**values).on_conflict_do_update(
                index_elements=["scope_key", "context_key", "honor_type", "rules_version_id"],
                set_=values,
            ))
        await self._session.flush()

    async def get_player_honors(
        self,
        player_id: int,
        rules_version_id: int,
        scope_key: str | None = None,
    ) -> list[PlayerIndividualHonorDTO]:
        stmt = select(IndividualHonorModel).where(
            IndividualHonorModel.player_id == player_id,
            IndividualHonorModel.rules_version_id == rules_version_id,
        )
        if scope_key is not None:
            stmt = stmt.where(IndividualHonorModel.scope_key == scope_key)
        stmt = stmt.order_by(
            IndividualHonorModel.scope_key.desc(),
            IndividualHonorModel.awarded_bonus_pts.desc(),
            IndividualHonorModel.honor_type,
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            PlayerIndividualHonorDTO(
                honor_id=row.id,
                honor_type=row.honor_type,
                scope_key=row.scope_key,
                scope_label=row.scope_label,
                context_label=row.context_label,
                source_season=row.source_season,
                competition_id=row.competition_id,
                metric_value=float(row.metric_value),
                metric_total=row.metric_total,
                metric_rate=float(row.metric_rate) if row.metric_rate is not None else None,
                bonus_pts=row.awarded_bonus_pts,
                is_provisional=_is_provisional(row),
                pending_bonus_pts=row.raw_bonus_pts if _is_provisional(row) else 0,
            )
            for row in rows
        ]
