#!/usr/bin/env bash
set -e
curl -fsS http://localhost:8000/health/live >/dev/null
curl -fsS http://localhost:3000/ >/dev/null
echo "smoke ok"