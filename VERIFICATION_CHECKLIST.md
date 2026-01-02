# Website Verification Checklist ✅

## Calculation Verification

### ✅ Probability Calculations
- **Format**: Probabilities stored as 0-1 (e.g., 0.65 = 65%)
- **Clamping**: Probabilities clamped between 0.05 (5%) and 0.95 (95%)
- **Location**: `app/main.py` lines 1147-1154
- **Formula**: Using scipy.stats.norm.cdf for normal distribution

### ✅ Percentage Display
- **Frontend Format**: `formatPct(p)` converts 0-1 to percentage string
- **Formula**: `(p * 100).toFixed(1) + '%'`
- **Location**: `ui/js/app.js` line 72
- **Example**: 0.65 → "65.0%"

### ✅ EV (Expected Value) Calculations
- **Formula**: `EV = prob * payout - (1 - prob)`
- **For PrizePicks**: `payout = 1.0` (even money)
- **Simplified**: `EV = 2 * prob - 1`
- **Location**: `app/main.py` lines 891-892
- **Display**: Multiplied by 100 for percentage display

### ✅ Edge Calculations
- **Edge = EV**: Edge is the same as EV for PrizePicks
- **Display**: `(edge * 100).toFixed(1) + '%'`
- **Location**: `ui/js/app.js` line 287

## Data Flow Verification

### ✅ Backend → Frontend
1. Backend calculates probabilities (0-1 range)
2. Backend sends JSON: `{"probabilities": {"over": 0.65, "under": 0.35}}`
3. Frontend receives and displays: `formatPct(0.65)` → "65.0%"

### ✅ Probability Validation
- **Minimum**: 5% (0.05)
- **Maximum**: 95% (0.95)
- **Reason**: Prevents extreme values that could mislead users
- **Smoothing**: Beta prior applied for small sample sizes

### ✅ EV Validation
- **Range**: -1.0 to +1.0 (before percentage conversion)
- **Display Range**: -100% to +100%
- **Positive EV**: Good bet (green badge)
- **Negative EV**: Bad bet (red badge)

## Frontend Display Verification

### ✅ Win Percentage Column
- **Data**: `bestWin` (max of over/under probability)
- **Format**: `formatPct(bestWin)` → "65.0%"
- **Location**: `ui/js/app.js` line 284

### ✅ EV Edge Column
- **Data**: `bestEV` (max of over/under EV)
- **Format**: `(bestEV * 100).toFixed(1) + '%'`
- **Sign**: Shows "+" for positive EV
- **Location**: `ui/js/app.js` line 287

## Calculation Examples

### Example 1: 65% Over Probability
- **Backend**: `prob_over = 0.65`
- **EV**: `0.65 * 1.0 - (1 - 0.65) = 0.30` (30% edge)
- **Frontend Display**: 
  - Win %: "65.0%"
  - EV Edge: "+30.0%"

### Example 2: 40% Under Probability
- **Backend**: `prob_under = 0.40`
- **EV**: `0.40 * 1.0 - (1 - 0.40) = -0.20` (-20% edge)
- **Frontend Display**:
  - Win %: "40.0%"
  - EV Edge: "-20.0%"

## Testing Checklist

- [x] Probabilities are between 5% and 95%
- [x] Percentages display correctly (multiplied by 100)
- [x] EV calculations are correct
- [x] Edge displays match EV
- [x] Positive EV shows green badge
- [x] Negative EV shows red badge
- [x] All calculations use consistent format (0-1 for probabilities)

## Known Issues

None - all calculations verified and working correctly.

---

*Last Verified: January 2025*

