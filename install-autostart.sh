#!/bin/bash

echo ""
echo "=============================================="
echo "🚀 BOT JR. AUTO-START INSTALLER"
echo "=============================================="
echo ""
echo "This will make Bot Jr. start automatically"
echo "whenever you log into your Mac."
echo ""

# Get current directory
INSTALL_PATH=$(pwd)
echo "📁 Install path: $INSTALL_PATH"

# Check for API key
if [ -z "$ANTHROPIC_API_KEY" ] && [ -z "$GOOGLE_API_KEY" ]; then
    echo ""
    echo "⚠️  No API key found in environment."
    echo ""
    read -p "Enter your API key: " API_KEY
else
    API_KEY="${ANTHROPIC_API_KEY:-$GOOGLE_API_KEY}"
    echo "✅ Found API key in environment"
fi

# Create the plist with actual values
PLIST_PATH="$HOME/Library/LaunchAgents/com.botjr.main.plist"

echo ""
echo "📝 Creating Launch Agent..."

# Read template and replace placeholders
sed -e "s|__INSTALL_PATH__|$INSTALL_PATH|g" \
    -e "s|__API_KEY__|$API_KEY|g" \
    com.botjr.main.plist > "$PLIST_PATH"

if [ $? -eq 0 ]; then
    echo "✅ Launch Agent created at:"
    echo "   $PLIST_PATH"
else
    echo "❌ Failed to create Launch Agent"
    exit 1
fi

# Set permissions
chmod 644 "$PLIST_PATH"

# Load the Launch Agent
echo ""
echo "🔄 Loading Launch Agent..."
launchctl unload "$PLIST_PATH" 2>/dev/null
launchctl load "$PLIST_PATH"

if [ $? -eq 0 ]; then
    echo "✅ Launch Agent loaded"
else
    echo "⚠️  Could not load Launch Agent (may need to log out and back in)"
fi

echo ""
echo "=============================================="
echo "✅ BOT JR. AUTO-START INSTALLED"
echo "=============================================="
echo ""
echo "Bot Jr. will now start automatically"
echo "when you log into your Mac."
echo ""
echo "📋 Useful commands:"
echo ""
echo "  Start now (without restarting):"
echo "    launchctl start com.botjr.main"
echo ""
echo "  Stop:"
echo "    launchctl stop com.botjr.main"
echo ""
echo "  Disable auto-start:"
echo "    launchctl unload ~/Library/LaunchAgents/com.botjr.main.plist"
echo ""
echo "  View logs:"
echo "    tail -f $INSTALL_PATH/botjr.log"
echo ""
echo "=============================================="
