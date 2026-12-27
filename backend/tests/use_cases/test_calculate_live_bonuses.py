from __future__ import annotations

import pytest

from sfa.application.use_cases.calculate_live_bonuses import CalculateLiveBonusesUseCase
from sfa.domain.individual_honors import IndividualHonorType
from sfa.domain.live_bonuses import LiveBonusRepositoryPort, MatchdayMinutes, MatchdayStanding, SeasonLeader
from sfa.domain.season_scope import AwardPeriodScope, ScopeKind, ScoreSource

WEIGHTS = {"La Liga": 0.9}


class FakeLiveBonusRepository(LiveBonusRepositoryPort):
    def __init__(self, standings=(), minutes=(), champions=None, leaders=()) -> None:
        self.standings, self.minutes = list(standings), list(minutes)
        self.champions, self.leaders = champions or {}, list(leaders)

    async def get_top_standings(self, scope):
        return self.standings

    async def get_matchday_minutes(self, scope):
        return self.minutes

    async def get_league_champions(self, scope):
        return self.champions

    async def get_season_leaders(self, scope, rules_version_id):
        return self.leaders


def _scope(season: str = "2026") -> AwardPeriodScope:
    return AwardPeriodScope(f"season-{season}", season, ScopeKind.AWARD_PERIOD, (ScoreSource(season, (1, 2)),))


def _standing(matchday, position=1, team=10, points=3, league=True) -> MatchdayStanding:
    return MatchdayStanding(
        1 if league else 2, "La Liga" if league else "Champions League", "2026", matchday, position, team, points,
    )


def _minutes(matchday, minutes=90, team=10, league=True) -> MatchdayMinutes:
    return MatchdayMinutes(1 if league else 2, "2026", matchday, team, 35, minutes)


async def _run(repo, scope=None):
    return await CalculateLiveBonusesUseCase(repo).execute(scope or _scope(), 5, WEIGHTS)


@pytest.mark.anyio
async def test_league_leader_earns_by_matchday_and_minutes() -> None:
    honors = await _run(FakeLiveBonusRepository([_standing(1), _standing(2)], [_minutes(1), _minutes(2, 45)]))

    assert [honor.awarded_bonus_pts for honor in honors] == [338]
    assert honors[0].metric_value == 2


@pytest.mark.anyio
async def test_second_place_and_pointless_leader_earn_nothing_in_a_league() -> None:
    standings = [_standing(1, points=0), _standing(2, position=2)]
    assert await _run(FakeLiveBonusRepository(standings, [_minutes(1), _minutes(2)])) == []


@pytest.mark.anyio
async def test_champions_league_pays_the_top_three() -> None:
    standings = [_standing(day, position=day, league=False) for day in (1, 2, 3)]
    honors = await _run(FakeLiveBonusRepository(standings, [_minutes(day, league=False) for day in (1, 2, 3)]))
    assert [honor.awarded_bonus_pts for honor in honors] == [800]


@pytest.mark.anyio
async def test_missing_snapshot_is_filled_only_between_the_same_leader() -> None:
    days = [_minutes(day) for day in (1, 2, 3)]
    same = await _run(FakeLiveBonusRepository([_standing(1), _standing(3)], days))
    changed = await _run(FakeLiveBonusRepository([_standing(1), _standing(3, team=11)], days))
    assert same[0].metric_value == 3
    assert changed[0].metric_value == 1


@pytest.mark.anyio
@pytest.mark.parametrize(("champion", "expected"), [(10, []), (11, [112])])
async def test_title_replaces_leadership_and_losing_it_keeps_half(champion, expected) -> None:
    honors = await _run(FakeLiveBonusRepository([_standing(1)], [_minutes(1)], {("2026", 1): champion}))
    assert [honor.awarded_bonus_pts for honor in honors] == expected


@pytest.mark.anyio
async def test_season_leads_are_capped() -> None:
    leaders = [SeasonLeader(35, metric, 1.0) for metric in ("a", "b", "c", "d")]
    honors = await _run(FakeLiveBonusRepository(leaders=leaders))
    assert [honor.awarded_bonus_pts for honor in honors] == [700, 700, 700, 0]
    assert all(honor.honor_type == IndividualHonorType.SEASON_LEAD for honor in honors)


@pytest.mark.anyio
async def test_past_seasons_are_untouched() -> None:
    repo = FakeLiveBonusRepository(leaders=[SeasonLeader(35, "a", 1.0)])
    assert await _run(repo, _scope("2025")) == []
