#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
export PYTHONPATH=.
exec uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload
