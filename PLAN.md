# Esports Tournament Operations Pipeline — Build Plan

## Overview

A complete esports tournament management pipeline that handles the full lifecycle:
registration and eligibility verification, ELO-based bracket seeding, match scheduling
across time zones, live results monitoring, dispute resolution with routing logic,
prize pool distribution, broadcast coordination, and post-tournament analytics.

All tools are real and available today: filesystem MCP for all data operations,
sequential-thinking for complex decisions (dispute resolution, seeding strategy),
and command phases with embedded Python for ELO calculations and prize math.

---

## Agents

| Agent | Model | Role |
|---|---|---|
| **tournament-director** | claude-opus-4-6 | Oversees tournament lifecycle — registration review, final approvals, dispute escalations, closeout |
| **bracket-manager** | claude-sonnet-4-6 | Generates and updates brackets, manages seeding, tracks advancement |
| **match-referee** | claude-sonnet-4-6 | Schedules matches, monitors results, flags disputes, validates outcomes |
| **broadcast-coordinator** | claude-haiku-4-5 | Plans broadcast schedule, assigns stream slots, generates viewer guides |
| **analytics-producer** | claude-sonnet-4-6 | Compiles tournament statistics, player performance, produces final report |

---

## Workflows

### Workflow 1: `tournament-setup` (default, run once)

Sets up the entire tournament from registration through broadcast planning.

**Phases:**

1. **collect-registrations** (agent: tournament-director)
   - Read `config/tournament-profile.yaml` for tournament rules (game, format, team size, regions)
   - Read `data/registrations.json` for submitted team/player entries
   - Verify eligibility: age, rank requirements, region restrictions, roster size
   - Write `data/verified-participants.json` with eligible teams and rejection reasons

2. **seed-brackets** (command: `scripts/calculate-seeding.sh`)
   - Python script reads `data/verified-participants.json` and `config/seeding-config.yaml`
   - Calculates composite seed score from ELO rating, recent win rate, and head-to-head history
   - Writes `data/seeding-results.json` with ordered seed list and seed scores

3. **generate-bracket** (agent: bracket-manager)
   - Read seeding results and tournament format (single-elim, double-elim, swiss, round-robin)
   - Generate bracket structure with match IDs, round numbers, and team assignments
   - Handle byes for non-power-of-2 participant counts
   - Write `data/bracket.json`

4. **schedule-matches** (agent: match-referee)
   - Read bracket, tournament profile (venue/online, time zones, match duration)
   - Schedule all round 1 matches with time slots respecting region time zones
   - Flag conflicts (same team back-to-back, venue capacity)
   - Write `data/match-schedule.json`

5. **plan-broadcast** (agent: broadcast-coordinator)
   - Read match schedule and `config/broadcast-config.yaml`
   - Assign stream channels to matches (main stage, side streams)
   - Generate caster assignments and break slots
   - Write `data/broadcast-plan.json`

6. **review-setup** (agent: tournament-director, DECISION)
   - Review all outputs: participants, bracket, schedule, broadcast plan
   - Decision: `approve` → done | `rework` → back to generate-bracket
   - Max 2 rework attempts

**Routing:**
```
collect-registrations → seed-brackets → generate-bracket → schedule-matches
  → plan-broadcast → review-setup
                        ↓ approve → ✅ done
                        ↓ rework → generate-bracket (max 2)
```

---

### Workflow 2: `match-operations` (scheduled: every 30 min during tournament)

Monitors live results and handles disputes.

**Phases:**

1. **monitor-results** (agent: match-referee)
   - Read `data/match-schedule.json` for matches due to complete
   - Read `data/match-results.json` for newly reported results
   - Validate result integrity (scores match format rules, no duplicates)
   - Write updated `data/match-results.json`

2. **update-bracket** (agent: bracket-manager)
   - Read confirmed results and current bracket
   - Advance winners, schedule next-round matches
   - Update `data/bracket.json` and `data/match-schedule.json`

3. **check-disputes** (agent: match-referee, DECISION)
   - Read `data/disputes.json` for filed protests
   - Evaluate evidence: screenshots, server logs, rule citations
   - Decision: `none` (no disputes) → next phase | `upheld` → resolve | `replay` → resolve
   - Verdicts: none, upheld, replay

4. **resolve-dispute** (agent: tournament-director)
   - Only reached if dispute exists
   - Apply ruling: adjust bracket, reverse result, or order replay
   - Update `data/bracket.json`, `data/match-results.json`, `data/dispute-rulings.json`
   - Write reasoning and precedent citation

5. **generate-standings** (command: `scripts/calculate-standings.sh`)
   - Python script computes current standings, map differentials, streak data
   - Writes `data/standings.json`

**Routing:**
```
monitor-results → update-bracket → check-disputes
                                      ↓ none → generate-standings → ✅ done
                                      ↓ upheld → resolve-dispute → update-bracket (rework, max 3)
                                      ↓ replay → resolve-dispute → update-bracket (rework, max 3)
```

---

### Workflow 3: `tournament-closeout` (run once, after final match)

Wraps up the tournament with prizes, analytics, and a final report.

**Phases:**

1. **calculate-prizes** (command: `scripts/calculate-prizes.sh`)
   - Python script reads `config/prize-pool.yaml` and final `data/bracket.json`
   - Calculates prize distribution per placement tier
   - Handles split for tied positions
   - Writes `data/prize-distribution.json`

2. **generate-analytics** (agent: analytics-producer)
   - Read all match results, bracket, disputes, standings
   - Compute: match duration stats, upset frequency, map popularity, player MVPs
   - Identify highlight matches (closest scores, biggest upsets)
   - Write `data/tournament-analytics.json`

3. **compile-final-report** (agent: tournament-director)
   - Read all data: analytics, prizes, disputes, bracket
   - Produce `reports/tournament-report.md` — comprehensive markdown report
   - Include bracket visualization (ASCII), prize table, key stats, dispute summary
   - Write `reports/tournament-report.md`

**Routing:**
```
calculate-prizes → generate-analytics → compile-final-report → ✅ done
```

---

## MCP Servers

| Server | Package | Purpose |
|---|---|---|
| filesystem | `@modelcontextprotocol/server-filesystem` | Read/write all config, data, and report files |
| sequential-thinking | `@modelcontextprotocol/server-sequential-thinking` | Complex reasoning for disputes, seeding strategy, bracket generation |

---

## Config Files

### `config/tournament-profile.yaml`
- Tournament name, game title, format (single-elim / double-elim / swiss / round-robin)
- Team size, max teams, regions allowed
- Match rules: best-of count, map pool, overtime rules
- Registration deadline, tournament dates
- Venue type (online/LAN), time zone preferences

### `config/seeding-config.yaml`
- ELO weight, win-rate weight, head-to-head weight
- Minimum games played threshold
- Regional seed distribution rules

### `config/broadcast-config.yaml`
- Stream channels (main, secondary, community)
- Caster pool with availability
- Break durations, ad slot timing
- Priority rules (higher-seed matches on main stream)

### `config/prize-pool.yaml`
- Total prize pool amount
- Distribution percentages by placement (1st: 40%, 2nd: 20%, 3rd-4th: 10% each, etc.)
- Bonus prizes (MVP, best play, sportsmanship)
- Currency and payment method

---

## Data Files (populated by pipeline)

| File | Written By | Contains |
|---|---|---|
| `data/registrations.json` | Pre-populated / manual | Team entries with rosters, ELO, region |
| `data/verified-participants.json` | collect-registrations | Eligible teams + rejection log |
| `data/seeding-results.json` | seed-brackets (script) | Ordered seed list with composite scores |
| `data/bracket.json` | generate-bracket / update-bracket | Full bracket structure with match results |
| `data/match-schedule.json` | schedule-matches / update-bracket | All match time slots and assignments |
| `data/match-results.json` | monitor-results | Reported and validated match outcomes |
| `data/broadcast-plan.json` | plan-broadcast | Stream assignments, caster schedule |
| `data/disputes.json` | Pre-populated / manual | Filed protests with evidence |
| `data/dispute-rulings.json` | resolve-dispute | Rulings with reasoning and precedent |
| `data/standings.json` | calculate-standings (script) | Current rankings, win/loss, differentials |
| `data/prize-distribution.json` | calculate-prizes (script) | Prize amounts per team/player |
| `data/tournament-analytics.json` | generate-analytics | Stats, highlights, MVPs |
| `data/history/` | Scripts | Periodic snapshots for trend tracking |

---

## Scripts

### `scripts/calculate-seeding.sh`
- Reads `data/verified-participants.json` and `config/seeding-config.yaml`
- Computes composite seed score: `(elo_weight * elo) + (winrate_weight * win_rate) + (h2h_weight * h2h_score)`
- Handles missing data gracefully (defaults to 1000 ELO, 50% win rate)
- Outputs ordered list to `data/seeding-results.json`

### `scripts/calculate-standings.sh`
- Reads `data/match-results.json` and `data/bracket.json`
- Computes: wins, losses, map differential, current streak, tiebreakers
- Writes `data/standings.json`

### `scripts/calculate-prizes.sh`
- Reads `config/prize-pool.yaml` and final placements from `data/bracket.json`
- Distributes prize pool by placement tier
- Handles ties with equal splits
- Writes `data/prize-distribution.json`

---

## Schedules

| Schedule | Cron | Workflow | Purpose |
|---|---|---|---|
| match-monitor | `*/30 * * * *` | match-operations | Check results and disputes every 30 min during tournament |

---

## README Outline

1. Title + description
2. How It Works — ASCII flow diagram showing all 3 workflows
3. Agents table
4. AO Features Demonstrated table
5. Quick Start (setup config, load registrations, run setup workflow)
6. Requirements (Node.js, Python 3, AO daemon, no API keys needed)
7. Project Layout tree
8. Workflow Details (setup, match-ops, closeout)
9. Domain Context (esports terms: ELO, brackets, swiss format, best-of series)
10. Sample Output (bracket ASCII, standings table, prize breakdown)

---

## AO Features Demonstrated

| Feature | Where |
|---|---|
| Scheduled workflows | match-operations runs every 30 min during tournament |
| Command phases | ELO seeding, standings, prize calculation scripts |
| Multi-agent pipeline | 5 agents across 3 workflows |
| Decision contracts | review-setup (approve/rework), check-disputes (none/upheld/replay) |
| Output contracts | Structured brackets, schedules, analytics |
| Phase routing | Rework bracket on setup rejection, re-update bracket on dispute upheld |
| Rework loops | review-setup max 2 reworks, dispute resolution max 3 reworks |
| Multiple workflows | Setup → operations → closeout lifecycle |
