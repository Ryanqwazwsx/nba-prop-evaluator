#!/usr/bin/env python3
"""Simple script to find rookie player IDs"""

from nba_api.stats.static import players

# Get ALL players
all_players = players.get_players()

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
        matches = []
        for p in all_players:
            full_name = p.get('full_name', '').lower()
            if first in full_name and last in full_name:
                matches.append(p)
        
        if matches:
            print(f"\n✅ {rookie.upper()} FOUND:")
            for m in matches:
                print(f"   ID: {m.get('id')}, Name: {m.get('full_name')}, Active: {m.get('is_active')}")
        else:
            print(f"\n❌ {rookie.upper()}: NOT FOUND in static list")
            
            # Try searching by last name only
            last_name_matches = [p for p in all_players if last in p.get('full_name', '').lower()]
            if last_name_matches:
                print(f"   (But found {len(last_name_matches)} players with last name '{last}'):")
                for m in last_name_matches[:5]:
                    print(f"      ID: {m.get('id')}, Name: {m.get('full_name')}, Active: {m.get('is_active')}")

print("\n" + "=" * 60)
print("SEARCH COMPLETE")
print("=" * 60)


