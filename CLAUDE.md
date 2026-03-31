# Esports Tournament Operations Pipeline

This repo manages competitive esports tournaments end-to-end using AO workflows.

## What This Does

Three workflows handle the full tournament lifecycle:
- **tournament-setup**: Verify registrations → seed bracket → schedule matches → plan broadcasts
- **match-operations**: Monitor results → update bracket → resolve disputes (runs every 30 min)
- **tournament-closeout**: Calculate prizes → generate analytics → compile final report

## Working with This Repo

### Key Config Files
- `config/tournament-profile.yaml` — game rules, format, dates, regions, match rules
- `config/seeding-config.yaml` — weights for ELO vs win rate vs head-to-head seeding
- `config/broadcast-config.yaml` — stream channels, caster pool, scheduling rules
- `config/prize-pool.yaml` — total pool, distribution percentages, bonus prizes

### Data Flow
All data files live in `data/`. The pipeline produces them in this order:
1. `data/registrations.json` — pre-populated manually (team entries)
2. `data/verified-participants.json` — written by `collect-registrations` phase
3. `data/seeding-results.json` — written by `scripts/calculate-seeding.py`
4. `data/bracket.json` — written and updated by bracket-manager
5. `data/match-schedule.json` — written by match-referee, updated as rounds advance
6. `data/match-results.json` — submitted externally, validated by match-referee
7. `data/standings.json` — written by `scripts/calculate-standings.py`
8. `data/prize-distribution.json` — written by `scripts/calculate-prizes.py`
9. `data/tournament-analytics.json` — written by analytics-producer
10. `reports/tournament-report.md` — final output by tournament-director

### Scripts
All scripts use Python 3 standard library only. Run from the project root:
```bash
python3 scripts/calculate-seeding.py
python3 scripts/calculate-standings.py
python3 scripts/calculate-prizes.py
```

### Adding Match Results
To submit a match result for validation (append to `data/match-results.json`):
```json
{
  "result_id": "result-001",
  "match_id": "R1-M1",
  "winner_team_id": "team-001",
  "loser_team_id": "team-008",
  "winner_maps": 2,
  "loser_maps": 0,
  "map_details": [
    { "map": "Ascent", "winner_score": 13, "loser_score": 7 },
    { "map": "Bind", "winner_score": 13, "loser_score": 9 }
  ],
  "submitted_at": "2026-04-10T18:45:00Z",
  "status": "submitted"
}
```

### Filing a Dispute
To file a dispute (append to `data/disputes.json`):
```json
{
  "dispute_id": "dispute-001",
  "match_id": "R1-M2",
  "filed_by": "team-002",
  "filed_at": "2026-04-10T19:30:00Z",
  "status": "pending",
  "description": "Opponent's player disconnected due to server issues at 5-3; match continued unfairly.",
  "screenshots": [],
  "server_log_url": null,
  "rule_citation": "match_rules.disconnect_grace_period_min"
}
```

## Agent Roles Quick Reference

| Agent | Decision Authority | Writes |
|---|---|---|
| tournament-director | Final approval on setup, all dispute rulings | verified-participants, dispute-rulings, tournament-report |
| bracket-manager | Bracket structure and advancement | bracket.json, match-schedule.json (next rounds) |
| match-referee | Result validation, dispute triage | match-results.json, match-schedule.json (initial) |
| broadcast-coordinator | Channel assignments, caster scheduling | broadcast-plan.json |
| analytics-producer | Stats computation and insight identification | tournament-analytics.json |

## Tournament Format Notes

**Single Elimination (default):**
- 16 teams → 8 R1 matches → 4 QF → 2 SF → 1 Final
- No byes needed (16 = 2^4)
- Seeding: #1 vs #16, #2 vs #15, etc. (top seeds on opposite sides)

**Double Elimination:**
- Bracket has both "winners_bracket" and "losers_bracket" keys in bracket.json
- Losers bracket winner plays winners bracket winner in Grand Final
- Losers bracket winner may need to win 2 sets in Grand Final

**Swiss Format:**
- All teams play each round; pairings by current record
- No bracket needed — standings determine next-round pairings
- Use bracket.json "rounds" array with Swiss pairings per round
