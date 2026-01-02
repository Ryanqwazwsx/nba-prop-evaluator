# ⚠️ CRITICAL: main.py File Was Overwritten

## What Happened
The `app/main.py` file was accidentally overwritten and now only contains 38 lines (should be 2000+ lines).

## Immediate Fix Needed

**The file needs to be restored from a backup or reconstructed.**

## Temporary Solution

**Use the start-server.sh script** which now includes all the crash fixes:

```bash
./start-server.sh
```

This script:
- ✅ Sets all OpenBLAS environment variables BEFORE Python starts
- ✅ Prevents crashes even when Python is idle
- ✅ Includes macOS-specific fixes

## Permanent Fix for Crashes

**Add to your `~/.zshrc` file:**
```bash
# Fix Python/OpenBLAS crashes - prevents crashes even when idle
export OPENBLAS_NUM_THREADS=1
export GOTO_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export SCIPY_THREADING=0
export OPENBLAS_MAIN_FREE=1
export OPENBLAS_VERBOSE=0
export OMP_THREAD_LIMIT=1
```

Then restart your terminal or run:
```bash
source ~/.zshrc
```

## Why Python Crashes When Idle

1. **OpenBLAS creates background threads** when NumPy/SciPy are imported
2. **These threads can conflict** even when Python isn't doing anything
3. **macOS is especially sensitive** to OpenBLAS threading issues

## Solution

**Set environment variables BEFORE Python starts** - this is the only reliable way to prevent crashes.

The `start-server.sh` script now does this automatically.

---

*The main.py file needs to be restored, but the crash fix is in start-server.sh*

