#!/bin/bash
# Start Arogyam backend server on all network interfaces

cd "$(dirname "$0")"
source .venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
