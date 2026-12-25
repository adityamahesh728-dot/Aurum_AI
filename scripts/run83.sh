#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/.venv/explain83:$PWD/.venv/advanced82"
export NUMBA_NUM_THREADS=1 NUMBA_CACHE_DIR="$PWD/data/ml/numba"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export MPLCONFIGDIR="$PWD/data/ml/mpl"
export XDG_CACHE_HOME="$PWD/data/ml/cache"
exec .venv/bin/python "$@"
