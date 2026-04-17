#!/bin/bash
# Run SpecGuard Streamlit app
export PYTHONPATH="$(dirname "$0")/src"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
/home/ukasahct/specguard_venv39/bin/streamlit run "$SCRIPT_DIR/src/specguard/ui/app.py"
