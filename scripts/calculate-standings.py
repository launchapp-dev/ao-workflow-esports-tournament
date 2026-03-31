#!/usr/bin/env python3
"""
calculate-standings.py

Reads data/match-results.json and data/bracket.json
Computes current standings: wins, losses, map differential, streak
Writes data/standings.json
"""

import json
import sys
from pathlib import Path
from collections import defaultdict


def main():
    root = Path(__file__).parent.parent

    results_path = root / "data" / "match-results.json"
    bracket_path = root / "data" / "bracket.json"
    output_path = root / "data" / "standings.json"

    if not results_path.exists():
        print("ERROR: data/match-results.json not found.", file=sys.stderr)
        sys.exit(1)

    with open(results_path) as f:
        results_data = json.load(f)

    bracket_data = {}
    if bracket_path.exists():
        with open(bracket_path) as f:
            bracket_data = json.load(f)

    confirmed_results = [r for r in results_data.get("results", []) if r.get("status") == "confirmed"]

    team_stats = defaultdict(lambda: {
        "wins": 0,
        "losses": 0,
        "maps_won": 0,
        "maps_lost": 0,
        "match_history": []
    })

    for result in confirmed_results:
        winner_id = result.get("winner_team_id")
        loser_id = result.get("loser_team_id")
        winner_maps = result.get("winner_maps", 0)
        loser_maps = result.get("loser_maps", 0)

        if not winner_id or not loser_id:
            continue

        team_stats[winner_id]["wins"] += 1
        team_stats[winner_id]["maps_won"] += winner_maps
        team_stats[winner_id]["maps_lost"] += loser_maps
        team_stats[winner_id]["match_history"].append("W")

        team_stats[loser_id]["losses"] += 1
        team_stats[loser_id]["maps_won"] += loser_maps
        team_stats[loser_id]["maps_lost"] += winner_maps
        team_stats[loser_id]["match_history"].append("L")

    def calculate_streak(history):
        if not history:
            return "—"
        streak_char = history[-1]
        count = 0
        for h in reversed(history):
            if h == streak_char:
                count += 1
            else:
                break
        return f"{count}{streak_char}"

    standings = []
    for team_id, stats in team_stats.items():
        map_diff = stats["maps_won"] - stats["maps_lost"]
        total = stats["wins"] + stats["losses"]
        win_pct = (stats["wins"] / total) if total > 0 else 0.0

        standings.append({
            "team_id": team_id,
            "wins": stats["wins"],
            "losses": stats["losses"],
            "win_pct": round(win_pct, 3),
            "maps_won": stats["maps_won"],
            "maps_lost": stats["maps_lost"],
            "map_differential": map_diff,
            "streak": calculate_streak(stats["match_history"])
        })

    standings.sort(key=lambda t: (t["wins"], t["map_differential"]), reverse=True)
    for i, row in enumerate(standings, 1):
        row["rank"] = i

    output = {
        "standings": standings,
        "total_matches_completed": len(confirmed_results),
        "generated_at": __import__("datetime").datetime.utcnow().isoformat() + "Z"
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Standings calculated. {len(standings)} teams ranked.")
    for row in standings:
        diff_str = f"+{row['map_differential']}" if row["map_differential"] >= 0 else str(row["map_differential"])
        print(f"  #{row['rank']:2d}  {row['team_id']:<12}  {row['wins']}W-{row['losses']}L  MapDiff: {diff_str}  Streak: {row['streak']}")


if __name__ == "__main__":
    main()
