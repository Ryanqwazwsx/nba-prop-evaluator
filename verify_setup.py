#!/usr/bin/env python3
"""
Verification script to check if everything is set up correctly.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_file_exists(filepath, description):
    """Check if a file exists."""
    if Path(filepath).exists():
        print(f"✅ {description}: {filepath}")
        return True
    else:
        print(f"❌ {description}: {filepath} (NOT FOUND)")
        return False

def check_python_package(package):
    """Check if a Python package is installed."""
    try:
        __import__(package)
        print(f"✅ Python package '{package}' is installed")
        return True
    except ImportError:
        print(f"❌ Python package '{package}' is NOT installed")
        return False

def check_database_connection():
    """Check if database connection works."""
    try:
        from app.database.connection import DATABASE_URL, engine
        from sqlalchemy import text
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        print(f"✅ Database connection successful: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")
        return True
    except Exception as e:
        print(f"⚠️  Database connection failed: {str(e)[:100]}")
        print("   (This is OK - app will use in-memory caching)")
        return False

def check_docker():
    """Check if Docker is available and PostgreSQL container is running."""
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=nba-prop-evaluator-db", "--format", "{{.Names}"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            print(f"✅ Docker PostgreSQL container is running: {result.stdout.strip()}")
            return True
        else:
            print("⚠️  Docker PostgreSQL container is not running")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("⚠️  Docker is not available or PostgreSQL container not running")
        return False

def main():
    print("🔍 NBA Prop Evaluator - Setup Verification")
    print("=" * 50)
    print()
    
    all_good = True
    
    # Check project structure
    print("📁 Project Structure:")
    all_good &= check_file_exists("app/main.py", "Backend main file")
    all_good &= check_file_exists("app/database/models.py", "Database models")
    all_good &= check_file_exists("frontend/package.json", "Frontend package.json")
    all_good &= check_file_exists("alembic.ini", "Alembic config")
    all_good &= check_file_exists(".env", "Environment file")
    print()
    
    # Check Python dependencies
    print("🐍 Python Dependencies:")
    all_good &= check_python_package("fastapi")
    all_good &= check_python_package("sqlalchemy")
    all_good &= check_python_package("alembic")
    all_good &= check_python_package("pandas")
    all_good &= check_python_package("numpy")
    print()
    
    # Check database
    print("🗄️  Database:")
    docker_ok = check_docker()
    db_ok = check_database_connection()
    if not db_ok and not docker_ok:
        print("   ℹ️  Database is optional - app will use in-memory caching")
    print()
    
    # Check frontend
    print("⚛️  Frontend:")
    if Path("frontend/node_modules").exists():
        print("✅ Frontend dependencies installed")
    else:
        print("⚠️  Frontend dependencies not installed (run: cd frontend && npm install)")
        all_good = False
    print()
    
    # Summary
    print("=" * 50)
    if all_good:
        print("✅ Everything looks good! You're ready to start the app.")
    else:
        print("⚠️  Some checks failed, but the app may still work.")
        print("   Database is optional - app will use in-memory caching if DB unavailable")
    print()
    print("To start:")
    print("  Backend:  ./start_server.sh")
    print("  Frontend: cd frontend && npm run dev")

if __name__ == "__main__":
    main()

