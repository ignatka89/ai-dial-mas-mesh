#!/bin/bash

echo "Testing all detected ports..."

for PORT in 45371 46551 45183 45577; do
    echo ""
    echo "=== Testing port $PORT ==="
    echo -n "Status: "
    STATUS=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:$PORT/v1/models" 2>/dev/null)
    echo "$STATUS"
    
    if [ "$STATUS" == "200" ]; then
        echo "✅ Port $PORT is accessible!"
        echo "Models:"
        curl -s "http://localhost:$PORT/v1/models" 2>/dev/null | head -20
    fi
done
