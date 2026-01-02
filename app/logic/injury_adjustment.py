from __future__ import annotations

from typing import Dict, List


IMPACT_WEIGHTS = {
    "out": 1.08,
    "doubtful": 1.05,
    "questionable": 1.03,
    "probable": 1.0,
}


def usage_shift_for_player(player_name: str, injuries: List[Dict]) -> float:
    """
    Returns a usage multiplier based on injuries.
    If the player themselves is OUT, returns very low usage.
    Otherwise, applies a small general boost if there are league-wide injuries.
    """
    if not injuries:
        return 1.0
    
    # Check if player themselves is injured
    player_name_lower = player_name.lower()
    for inj in injuries:
        inj_player = (inj.get("player") or inj.get("Player Name") or "").lower()
        if inj_player == player_name_lower:
            status = (inj.get("status") or inj.get("Current Status") or "").lower()
            if status == "out":
                return 0.01  # Player is out, minimal usage
            elif status in ["doubtful", "questionable"]:
                return 0.7  # Reduced usage if questionable/doubtful
    
    # General league-wide injury effect: small boost due to usage redistribution
    # This is a simplified heuristic - in production, would consider teammate injuries specifically
    has_major_injuries = any(
        (inj.get("status") or inj.get("Current Status") or "").lower() == "out"
        for inj in injuries
    )
    if has_major_injuries:
        return 1.02  # Small general boost
    return 1.0

