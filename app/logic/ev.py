from __future__ import annotations

from typing import Dict, Tuple
import numpy as np


def implied_odds(prob: float) -> float:
    """Convert probability to implied odds (American format)."""
    return max(prob, 1e-4) ** -1 - 1


def compute_confidence(prob_over: float, prob_under: float, sample_size: int = 25, variance: float = 1.0) -> float:
    """
    Compute confidence score based on probability certainty and data quality.
    
    Factors:
    - How far from 50/50 (more certainty = higher confidence)
    - Sample size (more data = higher confidence)
    - Variance (lower variance = higher confidence)
    """
    # Distance from 50/50 (0 to 1)
    certainty = abs(prob_over - 0.5) * 2
    
    # Sample size factor (normalize to 0-1, optimal at 30+ games)
    sample_factor = min(sample_size / 30.0, 1.0)
    
    # Variance factor (lower is better, normalize)
    variance_factor = max(0.0, 1.0 - min(variance / 10.0, 1.0))
    
    # Weighted combination
    confidence = 0.5 * certainty + 0.3 * sample_factor + 0.2 * variance_factor
    return float(min(max(confidence, 0.0), 1.0))


def get_recommendation_tier(ev: float, confidence: float, prob: float) -> str:
    """
    Determine recommendation tier based on EV and confidence.
    
    Tiers:
    - Elite: High EV (>5%) AND high confidence (>0.7) AND strong probability (>65% or <35%)
    - Strong: Good EV (>2%) AND decent confidence (>0.6)
    - Caution: Positive EV but low confidence OR high variance
    - Avoid: Negative EV OR confidence < 0.5
    """
    if confidence < 0.5:
        return "avoid"
    
    if ev < 0:
        return "avoid"
    
    strong_prob = prob > 0.65 or prob < 0.35
    
    if ev > 0.05 and confidence > 0.7 and strong_prob:
        return "elite"
    elif ev > 0.02 and confidence > 0.6:
        return "strong"
    elif ev > 0 and confidence >= 0.5:
        return "caution"
    else:
        return "avoid"


def smooth_probability(prob: float, alpha: float = 0.1) -> float:
    """
    Apply Laplace smoothing to prevent extreme probabilities.
    Pulls probability toward 0.5 by alpha amount.
    """
    return (1 - alpha) * prob + alpha * 0.5


def compute_ev(
    prob_over: float,
    prob_under: float,
    payout: float = 1.0,
    sample_size: int = 25,
    variance: float = 1.0,
    use_smoothing: bool = True
) -> Dict[str, float]:
    """
    Enhanced EV calculation with confidence scoring and recommendation tiers.
    
    Args:
        prob_over: Probability of going over
        prob_under: Probability of going under
        payout: Payout multiplier (default 1.0 for even money)
        sample_size: Number of data points used
        variance: Variance of the distribution
        use_smoothing: Whether to apply Laplace smoothing to extreme probabilities
    
    Returns:
        Dictionary with EV metrics, confidence, and recommendation
    """
    # Apply smoothing if enabled and probability is extreme
    if use_smoothing:
        if prob_over > 0.9 or prob_over < 0.1:
            prob_over = smooth_probability(prob_over, alpha=0.1)
            prob_under = 1.0 - prob_over
        if prob_under > 0.9 or prob_under < 0.1:
            prob_under = smooth_probability(prob_under, alpha=0.1)
            prob_over = 1.0 - prob_under
    
    # Ensure probabilities are valid
    p_over = float(min(max(prob_over, 0.001), 0.999))
    p_under = float(min(max(prob_under, 0.001), 0.999))
    
    # Normalize to sum to 1.0
    total = p_over + p_under
    p_over = p_over / total
    p_under = p_under / total
    
    # Calculate EV
    ev_over = p_over * payout - (1 - p_over)
    ev_under = p_under * payout - (1 - p_under)
    
    # Calculate confidence
    confidence = compute_confidence(p_over, p_under, sample_size, variance)
    
    # Determine recommendation tier
    best_ev = max(ev_over, ev_under)
    best_prob = p_over if ev_over > ev_under else p_under
    recommendation_tier = get_recommendation_tier(best_ev, confidence, best_prob)
    
    # Ensure all values are finite and valid
    import numpy as np
    
    def safe_float(value, default=0.0, min_val=-1e6, max_val=1e6):
        """Ensure float is finite and within bounds."""
        if not isinstance(value, (int, float)) or not np.isfinite(value):
            return default
        return float(max(min_val, min(max_val, float(value))))
    
    return {
        "true_odds_over": safe_float(implied_odds(p_over), default=1.0, min_val=0.0),
        "true_odds_under": safe_float(implied_odds(p_under), default=1.0, min_val=0.0),
        "ev_over": safe_float(ev_over, default=0.0, min_val=-10.0, max_val=10.0),
        "ev_under": safe_float(ev_under, default=0.0, min_val=-10.0, max_val=10.0),
        "edge_over": safe_float(ev_over, default=0.0, min_val=-10.0, max_val=10.0),
        "edge_under": safe_float(ev_under, default=0.0, min_val=-10.0, max_val=10.0),
        "confidence": safe_float(confidence, default=0.5, min_val=0.0, max_val=1.0),
        "recommendation_tier": recommendation_tier,
        "prob_over": safe_float(p_over, default=0.5, min_val=0.0, max_val=1.0),
        "prob_under": safe_float(p_under, default=0.5, min_val=0.0, max_val=1.0),
    }
