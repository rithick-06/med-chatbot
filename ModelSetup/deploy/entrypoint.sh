#!/bin/bash
set -e

SERVICE="$1"

if [ -z "$SERVICE" ]; then
  echo "Usage: $0 [webhooks | news-updater]"
  exit 1
fi

if [ "$SERVICE" = "webhooks" ]; then
  echo "Starting FastAPI webhook service..."
  exec uvicorn app.webhooks:app --host 0.0.0.0 --port 8000
elif [ "$SERVICE" = "news-updater" ]; then
  echo "Starting news updater..."
  exec python -u app/outbreak_detector.py
else
  echo "Unknown service: $SERVICE"
  exit 1
fi
