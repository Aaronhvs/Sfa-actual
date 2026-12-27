from __future__ import annotations

from collections import defaultdict

from sfa.domain.individual_honors import HonorScopeCategory, IndividualHonor, IndividualHonorType
from sfa.domain.live_bonuses import (
    CHAMPIONS_LEAGUE_NAME,
    LiveBonusPolicy,
    LiveBonusRepositoryPort,
    MatchdayStanding,
)
from sfa.domain.season_scope import AwardPeriodScope, ScopeKind


class CalculateLiveBonusesUseCase:
    """Rewards the squad of the current leaders and the season-wide number ones."""

    def __init__(self, repo: LiveBonusRepositoryPort, policy: LiveBonusPolicy | None = None) -> None:
        self._repo = repo
        self.policy = policy or LiveBonusPolicy()

    def applies_to(self, scope: AwardPeriodScope) -> bool:
        return scope.kind == ScopeKind.AWARD_PERIOD and scope.sources[0].season >= self.policy.first_season

    async def execute(
        self, scope: AwardPeriodScope, rules_version_id: int, competition_weights: dict[str, float],
    ) -> list[IndividualHonor]:
        if not self.applies_to(scope):
            return []
        return [
            *await self._team_bonuses(scope, rules_version_id, competition_weights),
            *await self._season_leads(scope, rules_version_id),
        ]

    async def _team_bonuses(
        self, scope: AwardPeriodScope, rules_version_id: int, weights: dict[str, float],
    ) -> list[IndividualHonor]:
        rewards: dict[tuple[str, int, int, int], float] = {}
        names: dict[int, str] = {}
        for row in _fill_missing_leaders(await self._repo.get_top_standings(scope)):
            # Before anyone has points the order is alphabetical, not earned.
            points = self._matchday_points(row, weights) if row.points > 0 else 0
            if points:
                rewards[(row.season, row.competition_id, row.matchday, row.team_id)] = points
                names[row.competition_id] = row.competition_name

        earned: dict[tuple[str, int, int, int], float] = defaultdict(float)
        matchdays: dict[tuple[str, int, int, int], int] = defaultdict(int)
        for item in await self._repo.get_matchday_minutes(scope):
            points = rewards.get((item.season, item.competition_id, item.matchday, item.team_id))
            if points is None or item.minutes <= 0:
                continue
            key = (item.season, item.competition_id, item.team_id, item.player_id)
            earned[key] += points * min(1.0, item.minutes / 90)
            matchdays[key] += 1

        champions = await self._repo.get_league_champions(scope)
        honors: list[IndividualHonor] = []
        for (season, competition_id, team_id, player_id), total in earned.items():
            is_league = names[competition_id] != CHAMPIONS_LEAGUE_NAME
            champion = champions.get((season, competition_id)) if is_league else None
            if champion == team_id:
                continue
            awarded = round(total * (self.policy.lost_title_ratio if champion is not None else 1.0))
            if awarded <= 0:
                continue
            honors.append(self._honor(
                scope, rules_version_id, player_id,
                honor_type=IndividualHonorType.LEAGUE_LEADER if is_league else IndividualHonorType.CHAMPIONS_PODIUM,
                category=HonorScopeCategory.DOMESTIC_LEAGUE if is_league else HonorScopeCategory.CHAMPIONS_LEAGUE,
                context_key=f"live:{season}:{competition_id}:{team_id}:{player_id}",
                context_label=names[competition_id],
                season=season,
                competition_id=competition_id,
                metric_value=matchdays[(season, competition_id, team_id, player_id)],
                raw=round(total),
                awarded=awarded,
                details={"live": True, "team_id": team_id},
            ))
        return honors

    def _matchday_points(self, row: MatchdayStanding, weights: dict[str, float]) -> float:
        if row.competition_name == CHAMPIONS_LEAGUE_NAME:
            podium = self.policy.champions_matchday_points
            return podium[row.position - 1] if row.position <= len(podium) else 0
        if row.position != 1:
            return 0
        return self.policy.league_matchday_points * weights.get(row.competition_name, 1.0)

    async def _season_leads(self, scope: AwardPeriodScope, rules_version_id: int) -> list[IndividualHonor]:
        granted: dict[int, int] = defaultdict(int)
        honors: list[IndividualHonor] = []
        leaders = await self._repo.get_season_leaders(scope, rules_version_id)
        for leader in sorted(leaders, key=lambda item: (item.metric, item.player_id)):
            raw = self.policy.season_lead_points
            awarded = min(raw, max(0, self.policy.season_lead_cap - granted[leader.player_id]))
            granted[leader.player_id] += awarded
            honors.append(self._honor(
                scope, rules_version_id, leader.player_id,
                honor_type=IndividualHonorType.SEASON_LEAD,
                category=HonorScopeCategory.AWARD_PERIOD,
                context_key=f"live:lead:{leader.metric}:{leader.player_id}",
                context_label=leader.metric,
                season=scope.sources[0].season,
                competition_id=None,
                metric_value=round(leader.value, 4),
                raw=raw,
                awarded=awarded,
                details={"live": True},
            ))
        return honors

    @staticmethod
    def _honor(
        scope: AwardPeriodScope, rules_version_id: int, player_id: int, *,
        honor_type: IndividualHonorType, category: HonorScopeCategory, context_key: str,
        context_label: str, season: str, competition_id: int | None, metric_value: float,
        raw: int, awarded: int, details: dict,
    ) -> IndividualHonor:
        return IndividualHonor(
            id=None,
            player_id=player_id,
            scope_key=scope.key,
            scope_label=scope.label,
            context_key=context_key,
            context_label=context_label,
            scope_category=category,
            honor_type=honor_type,
            source_season=season,
            competition_id=competition_id,
            rules_version_id=rules_version_id,
            metric_value=float(metric_value),
            metric_total=None,
            metric_rate=None,
            raw_bonus_pts=raw,
            awarded_bonus_pts=awarded,
            calculation_details=details,
        )


def _fill_missing_leaders(rows: list[MatchdayStanding]) -> list[MatchdayStanding]:
    """A lost snapshot is safe to infer only when the same team leads on both sides of the gap."""
    leaders: dict[tuple[str, int], dict[int, MatchdayStanding]] = defaultdict(dict)
    for row in rows:
        if row.position == 1:
            leaders[(row.season, row.competition_id)][row.matchday] = row
    filled = list(rows)
    for by_matchday in leaders.values():
        for matchday, before in by_matchday.items():
            after = by_matchday.get(matchday + 2)
            if after is None or matchday + 1 in by_matchday or after.team_id != before.team_id:
                continue
            filled.append(MatchdayStanding(
                competition_id=before.competition_id, competition_name=before.competition_name,
                season=before.season, matchday=matchday + 1, position=1,
                team_id=before.team_id, points=before.points,
            ))
    return filled
