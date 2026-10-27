#!/bin/bash
# Run SpecGuard Streamlit app
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$SCRIPT_DIR/src"
streamlit run "$SCRIPT_DIR/src/specguard/ui/app.py"
