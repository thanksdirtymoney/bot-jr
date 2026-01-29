# Bot Jr.

**Text Claude or Gemini from your iPhone via iMessage.**

A dead-simple AI assistant that runs on your Mac. No Docker, no servers, no complexity. Just works.

---

## What it does

You text yourself on iMessage → Bot Jr. sees it → sends it to Claude (or Gemini) → texts you back.

That's it. That's the whole thing.

## Why I built this

Saw Moltbot blow up, thought it was cool, tried to set it up, spent 3 hours fighting Docker, read about the security issues, gave up.

Built this instead. Took a weekend. Works great.

## Features

- **iMessage integration** - text from your iPhone, get responses on your iPhone
- **Claude OR Gemini** - use Anthropic's API or Google's free tier
- **19 commands** - `/help`, `/memory`, `/forget`, `/brief`, `/detailed`, etc.
- **Persistent memory** - remembers your preferences across restarts
- **Email fallback** - can also work via email if you prefer
- **Auto-start** - optional launch agent to run on login
- **100% local** - nothing leaves your Mac except API calls

## What it doesn't do

- No WhatsApp/Telegram/Discord (iMessage only)
- No browser automation
- No 50+ integrations
- No Docker
- No exposed servers
- No security nightmares

It's the "junior" version. Hence the name.

## Requirements

- Mac (macOS 11+)
- iPhone with iMessage
- Python 3.8+
- Claude API key OR Gemini API key

## Quick Start

```bash
# Clone it
git clone https://github.com/thanksdirtymoney/bot-jr.git
cd bot-jr

# Run setup
chmod +x setup.sh
./setup.sh

# Grant Full Disk Access to Terminal (required for iMessage)
# System Preferences > Privacy & Security > Full Disk Access > add Terminal

# Start it
python3 main.py
```

Text yourself. Wait 5 seconds. Magic.

## Commands

| Command | What it does |
|---------|--------------|
| `/help` | Show all commands |
| `/memory` | See what Bot Jr. remembers |
| `/remember [thing]` | Save something to memory |
| `/forget [thing]` | Remove from memory |
| `/clear` | Clear conversation history |
| `/brief` | Short responses mode |
| `/detailed` | Long responses mode |
| `/status` | Check system status |
| `/model [name]` | Switch Claude model |
| `/stop` | Shutdown Bot Jr. remotely |
| `/restart` | Restart Bot Jr. remotely |

## Cost

**With Claude:** ~$5-20/month depending on usage (API costs only)

**With Gemini:** Free. Google gives you 1,500 requests/day on the free tier.

## Config

Edit `config.json`:

```json
{
  "monitored_contact": "+1234567890",
  "poll_interval": 5,
  "claude_model": "claude-sonnet-4-20250514",
  "ai_provider": "claude"
}
```

Set `ai_provider` to `"gemini"` if you want to use Google's model instead.

## Auto-start on login

```bash
chmod +x install-autostart.sh
./install-autostart.sh
```

Bot Jr. will now start automatically when you log in.

## Troubleshooting

**"Cannot access Messages database"**
→ Grant Full Disk Access to Terminal, then restart Terminal

**"No API key"**
→ Run setup.sh again, or set `ANTHROPIC_API_KEY` / `GOOGLE_API_KEY` environment variable

**"Messages not detected"**
→ Make sure `monitored_contact` in config.json matches your phone number exactly (with country code)

## Project Structure

```
bot-jr/
├── main.py              # Run this
├── config.json          # Your settings
├── setup.sh             # Automated setup
├── claude_connector.py  # Claude API integration
├── gemini_connector.py  # Gemini API integration
├── imessage_monitor.py  # Watches for new texts
├── imessage_sender.py   # Sends responses
├── email_monitor.py     # Email integration (optional)
├── email_sender.py      # Email responses (optional)
├── memory_manager.py    # Persistent memory
├── command_handler.py   # Slash commands
└── install-autostart.sh # Launch agent installer
```

## Contributing

PRs welcome. Keep it simple though - that's the whole point.

## Support the project

If Bot Jr. is useful to you:

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-❤-red?logo=github)](https://github.com/sponsors/thanksdirtymoney)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-orange?logo=ko-fi)](https://ko-fi.com/thanksdirtymoney)

No pressure. It's free forever.

## License

MIT - do whatever you want with it.

---

*Built in a weekend because Moltbot was too complicated.*
