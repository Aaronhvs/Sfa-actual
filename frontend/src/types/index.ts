export interface SeasonItem {
  season: string
  key: string
  is_latest: boolean
  is_world_cup?: boolean
  label: string
  kind: 'award_period' | 'tournament' | 'all_time'
  includes_world_cup?: boolean
}

export function isWorldCupItem(item: SeasonItem): boolean {
  return item.is_world_cup === true
}

export interface SeasonsResponse {
  seasons: SeasonItem[]
}

export interface Competition {
  id: number
  name: string
  country: string
  factor: number
}

export interface TournamentCompetition {
  id: number
  name: string
  country: string
  season: string
  participant_kind: 'club' | 'national_team'
  total_fixtures: number
  completed_fixtures: number
  upcoming_fixtures: number
}

export interface TournamentTeam {
  id: number
  external_id: number | null
  name: string
}

export interface TournamentFixture {
  id: number
  external_id: number
  competition_id: number
  stage: string
  matchday: number | null
  played_at: string
  status: string
  home_goals: number | null
  away_goals: number | null
  home_team: TournamentTeam
  away_team: TournamentTeam
}

export interface TournamentStanding {
  position: number
  team: TournamentTeam
  points: number
}

export interface TournamentCatalogResponse {
  season: string
  competitions: TournamentCompetition[]
}

export interface TournamentDetailResponse {
  competition: TournamentCompetition
  standings_matchday: number | null
  fixtures: TournamentFixture[]
  standings: TournamentStanding[]
  champion: TournamentTeam | null
}

export interface TournamentFixtureGroup {
  competition: TournamentCompetition
  fixtures: TournamentFixture[]
}

export interface TournamentDashboardResponse {
  season: string
  selected_date: string | null
  previous_date: string | null
  next_date: string | null
  groups: TournamentFixtureGroup[]
}

export interface RankedPlayer {
  rank: number
  id: number
  name: string
  team: string
  team_logo_url: string | null
  position: string
  competition: string
  sfa_pts: number
  matches: number
  photo_url: string | null
  goals: number
  assists: number
  dribbles_won: number
  duels_won: number
  b1_bonus_pts: number
  b1_bonus_label: string | null
  /** Places gained (+) or lost (-) over the last 7 days; null when not comparable. */
  rank_change?: number | null
}

export interface RankingResponse {
  min_matches?: number
  season: string
  scope: string | null
  total: number
  ranking: RankedPlayer[]
  pagination: RankingPagination
}

export interface RankingPlayerExplanation {
  id: number
  player_id: number
  player_name: string | null
  team_name: string | null
  team_logo_url: string | null
  season: string
  competition_id: number | null
  rules_version_id: number | null
  scope: string
  rank: number
  variant: string
  status: string
  short_text: string
  long_text: string
  bullets: string[]
  evidence: Record<string, unknown>
  model_name: string | null
  prompt_version: string
  generated_at: string
}

export interface RankingExplanationsResponse {
  season: string
  scope: string
  explanations: RankingPlayerExplanation[]
}

export interface RankingPagination {
  page: number
  limit: number
  total_items: number
  total_pages: number
  has_next: boolean
  has_prev: boolean
}

export interface BreakdownEntry {
  count: number
  pts: number
}

export interface PlayerDetail {
  id: number
  name: string
  team: string
  position: string
  competition: string
  sfa_pts: number
  matches: number
  total_goals: number
  total_assists: number
  photo_url: string | null
  global_rank: number
  season: string
  breakdown: Record<string, BreakdownEntry> | null
  competitions: string[]
  available_seasons: string[]
  scope: string | null
  available_scopes: string[]
  b1_bonus_pts: number
  b1_bonus_label: string | null
}

export interface PlayerEvent {
  id: number
  competition: string
  stage: string
  fixture_id: number
  home_team: string
  away_team: string
  played_at: string
  minute: number
  event_type: string
  score_before: string | null
  score_diff: number | null
  m1: number
  m2: number
  m3: number
  m4: number
  mvisit: number
  pts: number
}

export interface FixtureBreakdownEntry {
  count: number
  pts: number
}

export interface PlayerFixture {
  fixture_id: number
  competition: string
  stage: string
  home_team: string
  away_team: string
  player_team: string | null
  played_at: string
  sfa_pts: number
  events_count: number
  minutes: number
  shots_total: number
  shots_on: number
  passes_total: number
  passes_accurate: number
  passes_key: number
  dribbles_won: number
  duels_won: number
  tackles_won: number
  interceptions: number
  blocks: number
  fouls_drawn: number
  clearances: number
  home_team_logo: string | null
  away_team_logo: string | null
  player_team_logo: string | null
  breakdown: Record<string, FixtureBreakdownEntry> | null
  rating: number | null
  fixture_external_id: number | null
  competition_id: number | null
}

export interface CompareResponse {
  season: string
  scope: string | null
  player_a: PlayerDetail
  player_b: PlayerDetail
  player_a_analytics: ComparePlayerAnalytics
  player_b_analytics: ComparePlayerAnalytics
}

export interface ComparePlayerAnalytics {
  stats: PlayerSeasonStats | null
  events: PlayerEvent[]
  fixtures: PlayerFixture[]
}

export interface PlayerSeasonStats {
  player_id: number
  competition_id: number | null
  season: string
  matches: number
  minutes: number
  goals: number
  assists: number
  shots_total: number
  shots_on: number
  passes_total: number
  passes_accuracy_avg: number
  passes_key: number
  dribbles_won: number
  dribbles_attempts: number
  dribbles_past: number
  duels_won: number
  duels_total: number
  tackles_won: number
  interceptions: number
  blocks: number
  fouls_drawn: number
  fouls_committed: number
  cards_yellow: number
  cards_red: number
  penalty_won: number
  saves: number
  goals_conceded: number
  rating_avg: number | null
  dribble_success_rate: number | null
  duel_win_rate: number | null
}

export interface WcTeam {
  id: number
  name: string
  external_id: number | null
}

export interface WcFixture {
  id: number
  external_id: number
  stage: string
  matchday: number | null
  played_at: string
  is_live: boolean
  status: string
  status_label: string
  elapsed: number | null
  home_goals: number | null
  away_goals: number | null
  home_winner?: boolean | null
  away_winner?: boolean | null
  home_team: WcTeam
  away_team: WcTeam
}

export interface WcFixturesResponse {
  fixtures: WcFixture[]
  season: string
}

export interface WcLiveResponse {
  live: WcFixture[]
  has_live: boolean
}

export interface WcStanding {
  group: string
  position: number
  team: WcTeam
  played: number
  won: number
  drawn: number
  lost: number
  goals_for: number
  goals_against: number
  goal_difference: number
  points: number
  form: string | null
}

export interface WcStandingsResponse {
  standings: WcStanding[]
  season: string
}

export interface WcVenue {
  name: string | null
  city: string | null
}

export interface WcLineupPlayer {
  external_id: number | null
  name: string
  number: number | null
  position: string | null
  grid: string | null
  player_id: number | null
  sfa_points: number | null
}

export interface WcTeamLineup {
  team: WcTeam
  formation: string | null
  coach_name: string | null
  coach_photo: string | null
  start_xi: WcLineupPlayer[]
  substitutes: WcLineupPlayer[]
}

export interface WcStatistic {
  label: string
  home_value: string | null
  away_value: string | null
  home_numeric: number | null
  away_numeric: number | null
}

export interface WcFixtureEvent {
  minute: number
  extra_minute: number
  team_external_id: number
  event_type: string
  player_name: string
  assist_name: string | null
}

export interface WcFixtureDetailResponse {
  fixture: WcFixture
  venue: WcVenue
  referee: string | null
  lineups: WcTeamLineup[]
  statistics: WcStatistic[]
  events: WcFixtureEvent[]
}

export interface TournamentMatchTeam {
  id: number
  name: string
  external_id: number | null
}

export interface TournamentMatchFixture {
  id: number
  external_id: number
  competition_id: number | null
  competition_name: string | null
  stage: string
  matchday: number | null
  played_at: string
  is_live: boolean
  status: string
  status_label: string
  elapsed: number | null
  home_goals: number | null
  away_goals: number | null
  home_winner: boolean | null
  away_winner: boolean | null
  home_team: TournamentMatchTeam
  away_team: TournamentMatchTeam
}

export interface TournamentMatchVenue {
  name: string | null
  city: string | null
}

export interface TournamentMatchLineupPlayer {
  external_id: number | null
  name: string
  number: number | null
  position: string | null
  grid: string | null
  player_id: number | null
  sfa_points: number | null
}

export interface TournamentMatchTeamLineup {
  team: TournamentMatchTeam
  formation: string | null
  coach_name: string | null
  coach_photo: string | null
  start_xi: TournamentMatchLineupPlayer[]
  substitutes: TournamentMatchLineupPlayer[]
}

export interface TournamentMatchStatistic {
  label: string
  home_value: string | null
  away_value: string | null
  home_numeric: number | null
  away_numeric: number | null
}

export interface TournamentMatchEvent {
  minute: number
  extra_minute: number
  team_external_id: number
  event_type: string
  player_name: string
  assist_name: string | null
}

export interface TournamentMatchMomentumBucket {
  minute_start: number
  minute_end: number
  home_points: number
  away_points: number
}

export interface TournamentMatchDetail {
  fixture: TournamentMatchFixture
  venue: TournamentMatchVenue
  referee: string | null
  lineups: TournamentMatchTeamLineup[]
  statistics: TournamentMatchStatistic[]
  events: TournamentMatchEvent[]
  sfa_momentum: TournamentMatchMomentumBucket[]
}

export interface WcTeamSFARankingItem {
  rank: number
  team_external_id: number
  team_name: string
  total_sfa_pts: number
  total_goals: number
  player_count: number
}

export interface WcTeamSFARankingResponse {
  season: string
  rankings: WcTeamSFARankingItem[]
}

export interface WcTopPlayer {
  rank: number
  player_id: number
  player_name: string
  team_name: string
  team_logo_url: string | null
  position: string
  total_pts: number
  matches_played: number
  photo_url: string | null
  goals: number
  assists: number
}

export interface WcTeamProfileResponse {
  team_external_id: number
  team_name: string
  total_sfa_pts: number
  total_goals: number
  top_players: WcTopPlayer[]
}

export interface PlayerCompetitionAchievement {
  achievement_id: number
  competition_id: number
  competition_name: string
  team_id: number
  team_name: string
  season: string
  phase: string
  title_count: number
  bonus_pts: number
}

export interface PlayerIndividualHonor {
  honor_id: number
  honor_type: 'top_scorer' | 'top_assister' | 'best_dribbler' | 'duel_king' | 'league_leader' | 'champions_podium' | 'season_lead'
  scope_key: string
  scope_label: string
  context_label: string
  source_season: string
  competition_id: number | null
  metric_value: number
  metric_total: number | null
  metric_rate: number | null
  bonus_pts: number
  /** True while the competition is still running: the player leads but earns no points yet. */
  is_provisional?: boolean
  pending_bonus_pts?: number
}

export type PlayerLeadMetric =
  | 'shot_conversion' | 'goals_per90' | 'goal_contributions_per90' | 'key_passes_per90' | 'dribbles_per90'
  | 'defensive_actions_per90' | 'duel_win_rate' | 'save_rate' | 'big_game_points_per90'

export interface PlayerLead {
  metric: PlayerLeadMetric
  rank: number
  tied: boolean
  qualified_count: number
  percentile: number
  group: {
    kind: 'scope' | 'competition' | 'scope_position' | 'competition_position'
    season: string | null
    competition_id: number | null
    competition_name: string | null
    position: string | null
  }
  value: number
  ranking_value: number
  method: 'per90' | 'wilson_lower_bound'
  numerator: number
  denominator: number
  minimums: { minutes: number | null; attempts: number | null; attempts_kind: string | null; events: number | null }
  details: Record<string, number>
}

export interface PlayerLeadsResponse {
  player_id: number
  scope: string | null
  scope_label: string | null
  supported: boolean
  policy_version: string
  rules_version_id: number | null
  items: PlayerLead[]
}

/** Best single-match SFA performance of a competition round (proposed endpoints, see MatchdayMvp.tsx). */
export interface MatchdayMvp {
  round_key: string
  round_label: string
  matchday: number | null
  complete: boolean
  pending_fixtures: number
  player: { id: number; name: string; team: string; position: string; photo_url: string | null }
  sfa_pts: number
  goals: number
  assists: number
  reasons: Array<'behind' | 'level' | 'big_rival' | 'away' | 'knockout'>
  fixture: {
    external_id: number
    played_at: string
    home_team: TournamentTeam
    away_team: TournamentTeam
    home_goals: number | null
    away_goals: number | null
    player_side: 'home' | 'away'
  }
}

export interface MatchdayMvpsResponse {
  competition_id: number
  season: string
  items: MatchdayMvp[]
}

export interface LatestMvpsResponse {
  season: string
  items: Array<{ competition: TournamentCompetition; mvp: MatchdayMvp }>
}
