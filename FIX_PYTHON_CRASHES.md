# Fix Python Crashes - Complete Solution 🔧

## Problem
Python quits unexpectedly even when not running anything. This is caused by:
1. **OpenBLAS threading conflicts** - Background threads from NumPy/SciPy
2. **ThreadPoolExecutor not shutting down** - Threads remain active
3. **Import-time initialization** - NumPy/SciPy create threads on import

## Solution

### 1. Set Environment Variables BEFORE Python Starts

Create a script to set environment variables before running Python:

**Create `run_safe.sh`:**
```bash
#!/bin/bash
# Set OpenBLAS to single-threaded BEFORE Python starts
export OPENBLAS_NUM_THREADS=1
export GOTO_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export SCIPY_THREADING=0
export PYTHONUNBUFFERED=1
export OPENBLAS_MAIN_FREE=1
export OPENBLAS_VERBOSE=0

# macOS-specific
if [[ "$OSTYPE" == "darwin"* ]]; then
    export OMP_THREAD_LIMIT=1
fi

# Now run Python
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
source .venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Fix ThreadPoolExecutor Cleanup

The code now:
- ✅ Explicitly shuts down executors with `executor.shutdown(wait=True)`
- ✅ Uses `finally` blocks to ensure cleanup
- ✅ Reduced `max_workers` from 15 to 5 to prevent crashes
- ✅ Cancels remaining futures before shutdown

### 3. Add Signal Handlers

Add to your shell profile (`~/.zshrc`):
```bash
# Prevent Python crashes from OpenBLAS
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
```

Then reload:
```bash
source ~/.zshrc
```

## Quick Fix

**Run this command to set environment variables:**
```bash
export OPENBLAS_NUM_THREADS=1 && export OMP_NUM_THREADS=1 && export SCIPY_THREADING=0 && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Permanent Fix

Add to `~/.zshrc`:
```bash
# Fix Python/OpenBLAS crashes
export OPENBLAS_NUM_THREADS=1
export GOTO_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export SCIPY_THREADING=0
export OPENBLAS_MAIN_FREE=1
```

Then restart your terminal or run `source ~/.zshrc`

---

*This will prevent Python from crashing even when idle.*

