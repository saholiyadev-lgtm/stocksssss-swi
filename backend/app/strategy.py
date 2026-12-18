from statistics import mean
from .config import *

def fundamental_score(f):
    # Transparent baseline scoring. Replace only after documented validation.
    score = 0.0
    score += 20 if f.net_profit > 0 else 0
    score += 15 if f.operating_cash_flow > 0 else 0
    score += 15 if f.revenue > 0 else 0
    score += 15 if f.debt_to_equity <= 1 else 0
    score += 15 if f.roe >= 15 else 0
    score += 10 if f.roce >= 15 else 0
    score += 10 if PROMOTER_MIN_EXCLUSIVE < f.promoter_holding < PROMOTER_MAX_EXCLUSIVE else 0
    return score

def qualifies_fundamentals(f):
    return (PROMOTER_MIN_EXCLUSIVE < f.promoter_holding < PROMOTER_MAX_EXCLUSIVE
            and f.net_profit > 0 and f.operating_cash_flow > 0
            and fundamental_score(f) >= FUNDAMENTAL_SCORE_MIN)

def low_distance(closes):
    if len(closes) < 2 or closes[-1] <= 0:
        return None
    low_52w = min(closes[-252:])
    return (closes[-1] - low_52w) / low_52w if low_52w else None

def margin_of_safety(price, intrinsic):
    if intrinsic <= 0:
        return None
    return (intrinsic - price) / intrinsic

def daily_breakout(bars, lookback=20):
    # Signal on close above the previous lookback highs; today's bar excluded from reference.
    if len(bars) < lookback + 1:
        return False, None
    prior_high = max(x.high for x in bars[-lookback-1:-1])
    today = bars[-1]
    return today.close > prior_high, prior_high

def next_average_trigger(weighted_average):
    return weighted_average * (1.0 - AVERAGING_STEP)
