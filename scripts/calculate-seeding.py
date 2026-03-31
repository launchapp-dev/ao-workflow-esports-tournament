#!/usr/bin/env python3
"""
calculate-seeding.py

Reads data/verified-participants.json and config/seeding-config.yaml
Computes composite seed scores and writes data/seeding-results.json

Composite score = (elo_weight * normalized_elo) + (win_rate_weight * win_rate) + (h2h_weight * h2h_score)
"""

import json
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    # Minimal YAML parser for simple flat/nested configs
    def load_yaml(text):
        import re
        result = {}
        current = result
        stack = [(0, result)]
        for line in text.splitlines():
            stripped = line.rstrip()
            if not stripped or stripped.startswith('#'):
                continue
            indent = len(line) - len(line.lstrip())
            if ':' in stripped:
                key, _, val = stripped.strip().partition(':')
                key = key.strip()
                val = val.strip()
                # Manage nesting
                while len(stack) > 1 and stack[-1][0] >= indent:
                    stack.pop()
                current = stack[-1][1]
                if val == '':
                    child = {}
                    current[key] = child
                    stack.append((indent, child))
                else:
                    try:
                        current[key] = float(val) if '.' in val else int(val)
                    except ValueError:
                        current[key] = val.strip('"\'')
        return result

    class yaml:
        @staticmethod
        def safe_load(f):
            return load_yaml(f.read())


def normalize_elo(elo, scale_min, scale_max, norm_min, norm_max):
    clamped = max(scale_min, min(scale_max, elo))
    return norm_min + (clamped - scale_min) / (scale_max - scale_min) * (norm_max - norm_min)


def main():
    root = Path(__file__).parent.parent

    participants_path = root / "data" / "verified-participants.json"
    seeding_config_path = root / "config" / "seeding-config.yaml"
    output_path = root / "data" / "seeding-results.json"

    if not participants_path.exists():
        print(f"ERROR: {participants_path} not found. Run collect-registrations phase first.", file=sys.stderr)
        sys.exit(1)

    with open(participants_path) as f:
        participants_data = json.load(f)

    with open(seeding_config_path) as f:
        try:
            import yaml as _yaml
            config = _yaml.safe_load(f)
        except ImportError:
            config = yaml.safe_load(f)

    weights = config.get("weights", {})
    elo_w = float(weights.get("elo", 0.50))
    wr_w = float(weights.get("win_rate", 0.30))
    h2h_w = float(weights.get("head_to_head", 0.20))

    defaults = config.get("defaults", {})
    default_elo = float(defaults.get("elo", 1000))
    default_wr = float(defaults.get("win_rate", 0.50))
    min_games = int(config.get("minimum_games_played", 10))

    norm = config.get("elo_normalization", {})
    scale_min = float(norm.get("scale_min", 800))
    scale_max = float(norm.get("scale_max", 2400))
    norm_min = float(norm.get("normalized_min", 0))
    norm_max = float(norm.get("normalized_max", 100))

    eligible_teams = participants_data.get("eligible", [])

    seeded = []
    for team in eligible_teams:
        elo = float(team.get("seed_elo", default_elo))
        win_rate = float(team.get("win_rate_30d", default_wr))
        games = int(team.get("games_played_30d", 0))

        if games < min_games:
            win_rate = default_wr

        normalized_elo = normalize_elo(elo, scale_min, scale_max, norm_min, norm_max)
        h2h_score = 50.0  # Neutral — no cross-team H2H data pre-tournament

        composite = (elo_w * normalized_elo) + (wr_w * win_rate * 100) + (h2h_w * h2h_score)

        seeded.append({
            "team_id": team["team_id"],
            "team_name": team["team_name"],
            "region": team["region"],
            "elo": elo,
            "normalized_elo": round(normalized_elo, 2),
            "win_rate_30d": win_rate,
            "games_played_30d": games,
            "h2h_score": h2h_score,
            "composite_score": round(composite, 2)
        })

    seeded.sort(key=lambda t: t["composite_score"], reverse=True)

    for i, team in enumerate(seeded, 1):
        team["seed"] = i

    output = {
        "seeding_method": "composite_elo_winrate_h2h",
        "weights": {"elo": elo_w, "win_rate": wr_w, "head_to_head": h2h_w},
        "total_seeded": len(seeded),
        "seeds": seeded
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Seeding complete. {len(seeded)} teams seeded.")
    for team in seeded:
        print(f"  #{team['seed']:2d}  {team['team_name']:<25} ELO={team['elo']}  Score={team['composite_score']}")


if __name__ == "__main__":
    main()
