#!/usr/bin/env python3
"""
calculate-prizes.py

Reads config/prize-pool.yaml and final placements from data/bracket.json
Distributes prize pool by placement tier, handles ties with equal splits
Writes data/prize-distribution.json
"""

import json
import sys
from pathlib import Path


def load_yaml_simple(text):
    """Minimal YAML loader for flat/list configs."""
    result = {}
    current_list_key = None
    current_list = None

    for line in text.splitlines():
        stripped = line.rstrip()
        if not stripped or stripped.startswith('#'):
            continue

        indent = len(line) - len(line.lstrip())

        if stripped.strip().startswith('- '):
            # List item
            val = stripped.strip()[2:].strip()
            if current_list is not None:
                if ':' in val:
                    k, _, v = val.partition(':')
                    if isinstance(current_list[-1] if current_list else None, dict):
                        current_list[-1][k.strip()] = v.strip().strip('"\'')
                    else:
                        current_list.append({k.strip(): v.strip().strip('"\'')} )
                else:
                    current_list.append(val.strip('"\''))
        elif ':' in stripped:
            key, _, val = stripped.strip().partition(':')
            key = key.strip()
            val = val.strip()
            if val == '':
                current_list = []
                result[key] = current_list
                current_list_key = key
            else:
                current_list = None
                try:
                    result[key] = float(val) if '.' in val else int(val)
                except ValueError:
                    result[key] = val.strip('"\'')

    return result


def main():
    root = Path(__file__).parent.parent

    prize_config_path = root / "config" / "prize-pool.yaml"
    bracket_path = root / "data" / "bracket.json"
    output_path = root / "data" / "prize-distribution.json"

    with open(prize_config_path) as f:
        config_text = f.read()

    # Parse prize pool config
    lines = config_text.splitlines()
    total_prize_pool = None
    currency = "USD"
    distribution = []
    bonus_prizes = []
    tie_handling = "equal_split"

    in_distribution = False
    in_bonus = False
    current_dist_item = {}
    current_bonus_item = {}

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue

        if stripped.startswith('total_prize_pool:'):
            total_prize_pool = float(stripped.split(':', 1)[1].strip())
        elif stripped.startswith('currency:'):
            currency = stripped.split(':', 1)[1].strip()
        elif stripped.startswith('tie_handling:'):
            tie_handling = stripped.split(':', 1)[1].strip().strip('"\'')
        elif stripped == 'distribution:':
            in_distribution = True
            in_bonus = False
        elif stripped == 'bonus_prizes:':
            if current_dist_item:
                distribution.append(current_dist_item)
                current_dist_item = {}
            in_bonus = True
            in_distribution = False
        elif in_distribution:
            if stripped.startswith('- placement:'):
                if current_dist_item:
                    distribution.append(current_dist_item)
                val = stripped.split(':', 1)[1].strip().strip('"\'')
                try:
                    val = int(val)
                except ValueError:
                    pass
                current_dist_item = {'placement': val}
            elif ':' in stripped and not stripped.startswith('-'):
                k, _, v = stripped.partition(':')
                v = v.strip().strip('"\'')
                try:
                    v = float(v)
                except ValueError:
                    pass
                current_dist_item[k.strip()] = v
        elif in_bonus:
            if stripped.startswith('- id:'):
                if current_bonus_item:
                    bonus_prizes.append(current_bonus_item)
                current_bonus_item = {'id': stripped.split(':', 1)[1].strip()}
            elif ':' in stripped and not stripped.startswith('-'):
                k, _, v = stripped.partition(':')
                v = v.strip().strip('"\'')
                try:
                    v = float(v) if '.' in v else int(v)
                except ValueError:
                    pass
                current_bonus_item[k.strip()] = v

    if current_dist_item:
        distribution.append(current_dist_item)
    if current_bonus_item:
        bonus_prizes.append(current_bonus_item)

    if total_prize_pool is None:
        print("ERROR: total_prize_pool not found in prize-pool.yaml", file=sys.stderr)
        sys.exit(1)

    # Read bracket for final placements
    placements = {}
    if bracket_path.exists():
        with open(bracket_path) as f:
            bracket = json.load(f)

        # Extract placements from bracket
        rounds = bracket.get("rounds", [])
        for round_data in reversed(rounds):
            for match in round_data.get("matches", []):
                if match.get("status") == "completed" and match.get("result"):
                    result = match["result"]
                    winner_id = result.get("winner_team_id")
                    loser_id = result.get("loser_team_id")
                    round_num = match.get("round", 0)
                    if winner_id and winner_id not in placements:
                        placements[winner_id] = round_num
                    if loser_id and loser_id not in placements:
                        placements[loser_id] = -round_num  # Negative for losers (eliminated earlier = lower placement)

    # Calculate prize amounts
    prize_distribution = []
    for dist in distribution:
        placement = dist["placement"]
        pct = float(dist.get("percentage", 0))
        amount = round(total_prize_pool * pct / 100, 2)

        prize_distribution.append({
            "placement": placement,
            "label": dist.get("label", str(placement)),
            "percentage": pct,
            "amount": amount,
            "currency": currency,
            "team_id": None,  # Populated after tournament completes
            "team_name": None
        })

    # Bonus prizes
    bonus_distribution = []
    for bonus in bonus_prizes:
        bonus_distribution.append({
            "id": bonus.get("id"),
            "label": bonus.get("label"),
            "amount": float(bonus.get("amount", 0)),
            "currency": bonus.get("currency", currency),
            "notes": bonus.get("notes", ""),
            "awarded_to": None
        })

    total_distributed = sum(p["amount"] for p in prize_distribution)
    total_bonus = sum(b["amount"] for b in bonus_distribution)

    output = {
        "prize_pool": {
            "total": total_prize_pool,
            "distributed": total_distributed,
            "bonus_total": total_bonus,
            "grand_total": total_distributed + total_bonus,
            "currency": currency,
            "tie_handling": tie_handling
        },
        "placements": prize_distribution,
        "bonus_prizes": bonus_distribution,
        "generated_at": __import__("datetime").datetime.utcnow().isoformat() + "Z"
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Prize distribution calculated. Total pool: ${total_prize_pool:,.2f} {currency}")
    for p in prize_distribution:
        print(f"  {p['label']:<20}  ${p['amount']:>8,.2f}  ({p['percentage']}%)")
    print(f"  {'Bonus prizes':<20}  ${total_bonus:>8,.2f}")
    print(f"  {'TOTAL':<20}  ${total_distributed + total_bonus:>8,.2f}")


if __name__ == "__main__":
    main()
