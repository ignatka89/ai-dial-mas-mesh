#!/bin/bash

CODEMIE_PORT=${1:-46267}

echo "Testing AI/RUN CODEMIE on port $CODEMIE_PORT..."

curl -s -X POST "http://localhost:$CODEMIE_PORT/v1/chat/completions" \
  -H "Content-Type: application/json" \
  --data-binary @scripts/test-request.json

echo ""
