# Installing nba-api with Python 3.13 and NumPy 2.0

The `nba-api==1.2.1` package has a dependency constraint `numpy<2.0.0`, but we need `numpy>=2.0.0` for Python 3.13 compatibility.

## Solution: Install nba-api with --no-deps

The numpy constraint may be overly conservative. Install nba-api without dependency checking:

```bash
source .venv/bin/activate
pip install nba-api==1.2.1 --no-deps
```

Then verify it works by running the application. If you encounter errors, we may need to:
1. Use a fork of nba-api that supports numpy 2.0
2. Temporarily use numpy 1.x (not ideal for Python 3.13)
3. Find an alternative NBA API library

## Alternative: Install all dependencies except nba-api first

```bash
# Install everything except nba-api
pip install -r requirements.txt --ignore-installed nba-api

# Then install nba-api with --no-deps
pip install nba-api==1.2.1 --no-deps
```

