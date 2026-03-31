# Esports Tournament Operations Pipeline

A complete esports tournament management pipeline that runs the full event lifecycle autonomously — registration verification, ELO-based bracket seeding, match scheduling across time zones, live results monitoring, dispute resolution with automatic routing, prize pool distribution, broadcast planning, and post-tournament analytics.

---

## How It Works

Three coordinated workflows run the tournament from start to finish:

```
WORKFLOW 1: tournament-setup (run once before tournament starts)
─────────────────────────────────────────────────────────────────
  collect-registrations  →  seed-brackets (script)  →  generate-bracket
         │                                                    │
         │                        ┌───────────────────────────┘
         │                        ↓
         │               schedule-matches  →  plan-broadcast  →  review-setup
         │                                                           │
         │                                             ┌── approve ──┘
         │                                             └── rework → generate-bracket (max 2)
         │
         └─ Ineligible teams flagged with rejection reasons

WORKFLOW 2: match-operations (scheduled every 30 min during active tournament)
────────────────────────────────────────────────────────────────────────────────
  monitor-results  →  update-bracket  →  check-disputes
                                               │
                              ┌────── none ────┘
                              ↓
                       calculate-standings   →  done

                              ┌──── upheld ───┐
                              ├──── replay ───┤
                              ↓               │
                       resolve-dispute  →  update-bracket (max 3 rework loops)

WORKFLOW 3: tournament-closeout (run once after final match)
────────────────────────────────────────────────────────────
  calculate-prizes (script)  →  generate-analytics  →  compile-final-report  →  done
```

---

## Agents

| Agent | Model | Role |
|---|---|---|
| **tournament-director** | claude-opus-4-6 | Registration review, dispute resolution, final report, setup approval |
| **bracket-manager** | claude-sonnet-4-6 | Generates and updates brackets, handles seeding and advancement |
| **match-referee** | claude-sonnet-4-6 | Schedules matches, monitors results, validates outcomes, flags disputes |
| **broadcast-coordinator** | claude-haiku-4-5 | Assigns matches to stream channels, caster scheduling, viewer guides |
| **analytics-producer** | claude-sonnet-4-6 | Stats, upsets, MVPs, highlight matches, final analytics report |

---

## AO Features Demonstrated

| Feature | Where |
|---|---|
| Scheduled workflows | `match-operations` runs every 30 min via cron |
| Command phases | `seed-brackets`, `calculate-standings`, `calculate-prizes` (Python scripts) |
| Multi-agent pipeline | 5 agents across 3 separate workflows |
| Decision contracts | `review-setup` (approve/rework), `check-disputes` (none/upheld/replay) |
| Output contracts | Structured JSON for bracket, schedule, analytics, prizes |
| Phase routing | Dispute routing: upheld/replay → resolve-dispute → update-bracket |
| Rework loops | Setup review max 2, dispute resolution max 3 |
| Multiple workflows | Setup → operations → closeout lifecycle |
| Manual-gate-ready | `review-setup` can be converted to a manual phase for human sign-off |

---

## Quick Start

```bash
# 1. Clone and enter the example
cd examples/esports-tournament

# 2. Edit config files to match your tournament
#    config/tournament-profile.yaml  — game, format, dates, regions
#    config/prize-pool.yaml          — prize amounts and distribution
#    config/broadcast-config.yaml   — stream channels and casters

# 3. Populate registrations
#    Edit data/registrations.json   — add your team entries

# 4. Start the daemon and run tournament setup
ao daemon start
ao workflow run tournament-setup

# 5. During the tournament — automatic via schedule, or run manually
ao workflow run match-operations

# 6. After the final match
ao workflow run tournament-closeout
```

---

## Project Layout

```
esports-tournament/
├── .ao/workflows/
│   ├── agents.yaml          # 5 agent profiles
│   ├── phases.yaml          # 11 phase definitions
│   ├── workflows.yaml       # 3 workflow pipelines
│   ├── mcp-servers.yaml     # filesystem + sequential-thinking
│   └── schedules.yaml       # match-monitor every 30 min
├── config/
│   ├── tournament-profile.yaml   # Game, format, rules, dates
│   ├── seeding-config.yaml       # ELO/win-rate weights for seeding
│   ├── broadcast-config.yaml     # Channels, casters, priorities
│   └── prize-pool.yaml           # Prize distribution percentages
├── data/
│   ├── registrations.json        # Input: submitted team entries
│   ├── verified-participants.json # Generated: eligible teams
│   ├── seeding-results.json      # Generated: ordered seed list
│   ├── bracket.json              # Generated: live bracket
│   ├── match-schedule.json       # Generated: all match time slots
│   ├── match-results.json        # Live: match outcomes
│   ├── broadcast-plan.json       # Generated: stream assignments
│   ├── disputes.json             # Live: filed protests
│   ├── dispute-rulings.json      # Generated: ruling records
│   ├── standings.json            # Generated: current rankings
│   ├── prize-distribution.json   # Generated: prize amounts
│   ├── tournament-analytics.json # Generated: stats and highlights
│   └── bracket-history/          # Snapshots of bracket state over time
├── scripts/
│   ├── calculate-seeding.py      # ELO composite scoring
│   ├── calculate-standings.py    # Win/loss/differential computation
│   └── calculate-prizes.py       # Prize pool distribution math
└── reports/
    └── tournament-report.md      # Generated: final public report
```

---

## Requirements

- **AO daemon** installed and running
- **Python 3** (standard library only — no pip installs needed)
- **Node.js** (for MCP servers via npx)
- **No API keys required** — uses only local filesystem and sequential-thinking MCP

---

## Domain Reference

| Term | Meaning |
|---|---|
| ELO | Skill rating system — higher = stronger player/team |
| BO3 / BO5 | Best of 3 or 5 maps — win 2 of 3 or 3 of 5 to advance |
| Single elimination | Lose once and you're out |
| Double elimination | Must lose twice to be eliminated (has losers bracket) |
| Swiss format | Everyone plays N rounds; no eliminations until later |
| Seed | Your ranked position entering the bracket (seed 1 = strongest) |
| Bye | Automatic advancement when bracket has an odd number of teams |
| Map differential | Maps won minus maps lost — used as tiebreaker |

---

## Sample Output

After `tournament-setup`, the bracket might look like:

```
ROUND 1                    SEMIFINALS              FINAL
─────────────────────────────────────────────────────────
#1 Neon Voltage  ─────┐
                      ├── ???  ─────┐
#8 Dragon's Den  ─────┘             │
                                    ├── FINAL
#4 Crimson Tide  ─────┐             │
                      ├── ???  ─────┘
#5 Arctic Wolves ─────┘

#2 Iron Citadel  ─────┐
                      ├── ???
#7 Storm Protocol─────┘

#3 Phantom Strike─────┐
                      ├── ???
#6 Solar Flare   ─────┘
```

After `tournament-closeout`, prize distribution:

```
Champion (1st)     $4,000.00   (40%)
Runner-Up (2nd)    $2,000.00   (20%)
3rd Place          $1,200.00   (12%)
4th Place          $  800.00   ( 8%)
Top 6 (x2)        $  500.00   ( 5% each)
Top 8 (x2)        $  250.00   (2.5% each)
─────────────────────────────────────
Total              $9,500.00
Bonus Prizes       $1,000.00
Grand Total       $10,500.00
```
