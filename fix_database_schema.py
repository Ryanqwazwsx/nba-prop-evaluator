#!/usr/bin/env python3
"""
Script to fix database schema if player_id column type is incorrect.
This ensures player_id is VARCHAR (String) not INTEGER.
"""

import os
import sys
from sqlalchemy import create_engine, text, inspect
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator"
)

def check_and_fix_schema():
    """Check database schema and fix if needed."""
    engine = create_engine(DATABASE_URL)
    
    with engine.connect() as conn:
        # Check current column type
        result = conn.execute(text("""
            SELECT data_type 
            FROM information_schema.columns 
            WHERE table_name = 'player_game_logs' 
            AND column_name = 'player_id'
        """))
        
        row = result.fetchone()
        if row:
            current_type = row[0]
            print(f"Current player_id type: {current_type}")
            
            if current_type != 'character varying':
                print(f"⚠️  player_id is {current_type}, should be VARCHAR")
                print("Fixing schema...")
                
                # Alter column type
                conn.execute(text("""
                    ALTER TABLE player_game_logs 
                    ALTER COLUMN player_id TYPE VARCHAR USING player_id::text
                """))
                conn.commit()
                print("✅ Fixed player_id column type")
            else:
                print("✅ player_id column type is correct (VARCHAR)")
        else:
            print("⚠️  player_id column not found - table may not exist")
    
    engine.dispose()

if __name__ == "__main__":
    try:
        check_and_fix_schema()
        print("\n✅ Schema check complete")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

