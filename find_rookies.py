#!/usr/bin/env python3
"""Script to find rookie player IDs in NBA API static list"""

from nba_api.stats.static import players
import pandas as pd

# Get ALL players (active + inactive/historical)
all_players = players.get_players()
df = pd.DataFrame(all_players)

# Search for our missing rookies
rookies_to_find = ['alex sarr', 'noah clowney', 'bilal coulibaly', 'egor dëmin', 'danny wolf']

print("=" * 60)
print("SEARCHING FOR ROOKIES IN NBA API STATIC LIST")
print("=" * 60)

for rookie in rookies_to_find:
    name_parts = rookie.split()
    if len(name_parts) >= 2:
        first = name_parts[0].lower()
        last = name_parts[-1].lower()
        
        # Search for players with matching first and last name
        matches = df[
            df['full_name'].str.lower().str.contains(first, case=False, na=False) &
            df['full_name'].str.lower().str.contains(last, case=False, na=False)
        ]
        
        if len(matches) > 0:
            print(f"\n✅ {rookie.upper()} FOUND:")
            print(matches[['id', 'full_name', 'is_active']].to_string(index=False))
        else:
            print(f"\n❌ {rookie.upper()}: NOT FOUND in static list")
            
            # Try searching by last name only
            last_name_matches = df[df['full_name'].str.lower().str.contains(last, case=False, na=False)]
            if len(last_name_matches) > 0:
                print(f"   (But found {len(last_name_matches)} players with last name '{last}'):")
                print(last_name_matches[['id', 'full_name', 'is_active']].head(5).to_string(index=False))

print("\n" + "=" * 60)
print("SEARCH COMPLETE")
print("=" * 60)


