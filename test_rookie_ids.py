#!/usr/bin/env python3
"""Test script to verify rookie player IDs"""

import sys
sys.path.insert(0, '/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator')

from app.data_ingestion.nba_stats import find_player_id

players = ['Alex Sarr', 'Noah Clowney', 'Bilal Coulibaly', 'Egor Dëmin', 'Danny Wolf']

print('Testing player ID lookup:')
print('=' * 60)
for p in players:
    pid = find_player_id(p)
    status = f"ID: {pid}" if pid else "NOT FOUND (will be skipped)"
    print(f'{p:20} -> {status}')
print('=' * 60)


