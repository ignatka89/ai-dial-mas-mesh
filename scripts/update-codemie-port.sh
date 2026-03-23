#!/bin/bash

# Script to auto-detect AI/RUN CODEMIE proxy port and update VS Code settings

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VSCODE_SETTINGS="$PROJECT_ROOT/.vscode/settings.json"
CLAUDE_SETTINGS="$PROJECT_ROOT/.claude/settings.json"

echo "🔍 Detecting AI/RUN CODEMIE proxy port..."

# Find AI/RUN CODEMIE proxy port by testing which port responds to /v1/models
echo "Testing potential proxy ports..."
PORT=""
for TEST_PORT in $(lsof -i -P -n 2>/dev/null | grep LISTEN | grep node | grep -oE ':[0-9]{5}' | grep -oE '[0-9]{5}' | sort -u); do
    STATUS=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:$TEST_PORT/v1/models" 2>/dev/null)
    if [ "$STATUS" == "200" ]; then
        PORT=$TEST_PORT
        break
    fi
done

if [ -z "$PORT" ]; then
    echo "❌ AI/RUN CODEMIE proxy not found!"
    echo "Please make sure AI/RUN CODEMIE is running."
    exit 1
fi

echo "✅ Found AI/RUN CODEMIE proxy on port: $PORT"

# Test if proxy is responding
echo "🧪 Testing proxy connection..."
RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:$PORT/v1/models" 2>/dev/null)

if [ "$RESPONSE" != "200" ]; then
    echo "⚠️  Warning: Proxy on port $PORT is not responding (HTTP $RESPONSE)"
    echo "Continuing anyway..."
fi

# Update .vscode/settings.json
echo "📝 Updating .vscode/settings.json..."
if [ -f "$VSCODE_SETTINGS" ]; then
    # Backup existing settings
    cp "$VSCODE_SETTINGS" "$VSCODE_SETTINGS.backup"
    
    # Update port in settings
    sed -i "s|http://localhost:[0-9]\{5\}|http://localhost:$PORT|g" "$VSCODE_SETTINGS"
    echo "✅ Updated .vscode/settings.json with port $PORT"
else
    echo "⚠️  .vscode/settings.json not found, creating new one..."
    mkdir -p "$PROJECT_ROOT/.vscode"
    cat > "$VSCODE_SETTINGS" <<EOF
{
  "claudeCode.disableLoginPrompt": true,
  "claudeCode.environmentVariables": {
    "ANTHROPIC_BASE_URL": "http://localhost:$PORT",
    "ANTHROPIC_API_KEY": "dummy-key",
    "NO_PROXY": "localhost,127.0.0.1"
  },
  "claudeCode.customModel": "claude-4-5-sonnet"
}
EOF
    echo "✅ Created .vscode/settings.json with port $PORT"
fi

# Update .claude/settings.json
echo "📝 Updating .claude/settings.json..."
mkdir -p "$PROJECT_ROOT/.claude"
cat > "$CLAUDE_SETTINGS" <<EOF
{
  "apiProvider": "anthropic",
  "apiBaseUrl": "http://localhost:$PORT",
  "apiKey": "dummy-key",
  "model": "claude-4-5-sonnet",
  "disableLoginPrompt": true
}
EOF
echo "✅ Updated .claude/settings.json with port $PORT"

echo ""
echo "🎉 Configuration updated successfully!"
echo "   Port: $PORT"
echo ""
echo "⚠️  Important: Please restart VS Code for changes to take effect!"
echo ""
echo "Run this script whenever AI/RUN CODEMIE restarts with a new port."
