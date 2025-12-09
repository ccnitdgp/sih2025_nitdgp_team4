#!/bin/bash
set -e

echo "Waiting for database to be ready..."
sleep 5

echo "Running demo seed..."
python scripts/seed_demo.py

echo "Starting API server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
