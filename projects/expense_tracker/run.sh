#!/usr/bin/env bash
set -e
uvicorn server.main:app --host 127.0.0.1 --port 8000 --reload
