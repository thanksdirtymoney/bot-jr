#!/bin/bash

echo ""
echo "=============================================="
echo "🤖 BOT JR. SETUP"
echo "   AI, simplified."
echo "=============================================="
echo ""

# Check if running on macOS
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "✅ Running on macOS"
    PLATFORM="mac"
else
    echo "⚠️  Not running on macOS"
    echo "   iMessage will not work - consider using email mode"
    PLATFORM="other"
fi

echo ""

# Check Python version
echo "Checking Python..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
    echo "✅ Python $PYTHON_VERSION found"
else
    echo "❌ Python 3 not found"
    echo "   Please install Python 3 from https://www.python.org/downloads/"
    exit 1
fi

echo ""

# Install required packages
echo "Installing Python packages..."
echo ""

# Check for pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 not found"
    exit 1
fi

# Install anthropic (for Claude)
echo "Installing anthropic package (for Claude)..."
pip3 install --upgrade anthropic --quiet
if [ $? -eq 0 ]; then
    echo "✅ anthropic installed"
else
    echo "⚠️  Failed to install anthropic (Claude won't work)"
fi

# Install google-generativeai (for Gemini)
echo "Installing google-generativeai package (for Gemini)..."
pip3 install --upgrade google-generativeai --quiet
if [ $? -eq 0 ]; then
    echo "✅ google-generativeai installed"
else
    echo "⚠️  Failed to install google-generativeai (Gemini won't work)"
fi

echo ""

# Configuration
echo "=============================================="
echo "📝 CONFIGURATION"
echo "=============================================="
echo ""

# Ask for communication method
echo "Which communication method do you want to use?"
echo "  1) iMessage (Mac only)"
echo "  2) Email (works everywhere)"
echo ""
read -p "Enter choice (1 or 2): " COMM_CHOICE

if [ "$COMM_CHOICE" == "2" ]; then
    COMM_METHOD="email"
else
    COMM_METHOD="imessage"
fi

echo ""

# Ask for AI provider
echo "Which AI provider do you want to use?"
echo "  1) Claude (Anthropic) - Best quality, paid API"
echo "  2) Gemini (Google) - Free tier available!"
echo ""
read -p "Enter choice (1 or 2): " AI_CHOICE

if [ "$AI_CHOICE" == "2" ]; then
    AI_PROVIDER="gemini"
    API_VAR="GOOGLE_API_KEY"
    API_URL="https://makersuite.google.com/app/apikey"
else
    AI_PROVIDER="claude"
    API_VAR="ANTHROPIC_API_KEY"
    API_URL="https://console.anthropic.com/settings/keys"
fi

echo ""

# Get contact info based on communication method
if [ "$COMM_METHOD" == "imessage" ]; then
    echo "Enter your phone number or Apple ID email"
    echo "(This is the sender ID that will be monitored)"
    echo ""
    read -p "Phone/Email: " CONTACT_ID
else
    echo "Enter your email address for monitoring:"
    read -p "Email: " EMAIL_ADDRESS
    echo ""
    echo "Enter your app-specific password:"
    echo "(For Gmail: https://myaccount.google.com/apppasswords)"
    read -s -p "Password: " EMAIL_PASSWORD
    echo ""
fi

echo ""

# Update config.json using Python (more reliable than jq)
echo "Updating configuration..."

python3 << EOF
import json

# Load config
with open('config.json', 'r') as f:
    config = json.load(f)

# Update settings
config['communication_method'] = '$COMM_METHOD'
config['ai_provider'] = '$AI_PROVIDER'

if '$COMM_METHOD' == 'imessage':
    config['imessage']['monitored_contacts'] = ['$CONTACT_ID'] if '$CONTACT_ID' else []
else:
    config['email']['email_address'] = '$EMAIL_ADDRESS'
    config['email']['app_password'] = '$EMAIL_PASSWORD'

# Save config
with open('config.json', 'w') as f:
    json.dump(config, f, indent=2)

print("✅ Configuration saved")
EOF

echo ""

# Check for API key
echo "=============================================="
echo "🔑 API KEY SETUP"
echo "=============================================="
echo ""

if [ -z "${!API_VAR}" ]; then
    echo "⚠️  $API_VAR not found in environment"
    echo ""
    echo "To set up your API key:"
    echo ""
    echo "1. Get your key from: $API_URL"
    echo ""
    echo "2. Add to your shell profile (~/.zshrc or ~/.bash_profile):"
    echo "   export $API_VAR='your-api-key-here'"
    echo ""
    echo "3. Reload your shell:"
    echo "   source ~/.zshrc"
    echo ""
    echo "4. Run this setup again or start the assistant"
else
    echo "✅ $API_VAR found in environment"
fi

echo ""

# macOS permissions
if [ "$PLATFORM" == "mac" ] && [ "$COMM_METHOD" == "imessage" ]; then
    echo "=============================================="
    echo "🔐 MACOS PERMISSIONS (Important!)"
    echo "=============================================="
    echo ""
    echo "For iMessage to work, you MUST grant Full Disk Access:"
    echo ""
    echo "1. Open System Preferences > Security & Privacy > Privacy"
    echo "2. Select 'Full Disk Access' from the left sidebar"
    echo "3. Click the lock icon (bottom left) and enter password"
    echo "4. Click '+' and add Terminal"
    echo "   (Located at: /Applications/Utilities/Terminal.app)"
    echo "5. RESTART Terminal completely"
    echo ""
    read -p "Press Enter when you've done this (or to skip for now)..."
fi

echo ""

# Make scripts executable
chmod +x main.py 2>/dev/null
chmod +x imessage_monitor.py 2>/dev/null
chmod +x imessage_sender.py 2>/dev/null
chmod +x email_monitor.py 2>/dev/null
chmod +x email_sender.py 2>/dev/null
chmod +x claude_connector.py 2>/dev/null
chmod +x gemini_connector.py 2>/dev/null
chmod +x memory_manager.py 2>/dev/null
chmod +x command_handler.py 2>/dev/null

echo "=============================================="
echo "✅ BOT JR. SETUP COMPLETE"
echo "=============================================="
echo ""
echo "To start Bot Jr.:"
echo "  python3 main.py"
echo ""
echo "To run in background:"
echo "  nohup python3 main.py > botjr.log 2>&1 &"
echo ""
echo "Once running, send these commands via text:"
echo "  /help    - Show all commands"
echo "  /status  - Check current settings"
echo "  /stop    - Shutdown Bot Jr."
echo ""
echo "=============================================="
echo ""
