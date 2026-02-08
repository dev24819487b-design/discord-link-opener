# Discord Link Opener

Watches specified Discord channels for links from whitelisted domains. When someone reacts to a message with the trigger emoji, it opens the links in your browser.

Built for catching presale links the moment they drop — with a reaction gate so you control what actually opens.

## How It Works

1. Bot watches your configured channels
2. When a message contains whitelisted links, it logs them
3. React with the trigger emoji (default: 🎟️) to open the links
4. Links open in your default browser

## Setup

### 1. Create a Discord Bot

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and give it a name
3. Go to "Bot" tab and click "Add Bot"
4. Under "Privileged Gateway Intents", enable **Message Content Intent**
5. Copy the bot token

### 2. Invite the Bot to Your Server

1. Go to "OAuth2" > "URL Generator"
2. Select scopes: `bot`
3. Select permissions: `Read Messages/View Channels`, `Read Message History`
4. Copy the URL and open it to invite the bot

### 3. Configure

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml`:
- Add your bot token
- Add channel IDs to watch (right-click channel > Copy ID)
- Edit the domain whitelist
- Set your trigger emoji

### 4. Install & Run

```bash
pip install -r requirements.txt
python link_opener.py
```

## Configuration

```yaml
# Channel IDs to watch
watch_channels:
  - 1234567890123456789

# Only open links from these domains
whitelist:
  - ticketmaster.com
  - axs.com
  - livenation.com

# React with this emoji to trigger link opening
trigger_emoji: "🎟️"

# Browser settings
browser:
  new_window: false  # true = new window, false = new tab
  delay: 0.5         # delay between opening multiple links
```

## Usage

```bash
# Normal run
python link_opener.py

# With custom config
python link_opener.py -c /path/to/config.yaml

# Verbose/debug mode
python link_opener.py -v
```

## Example Flow

```
12:00:01 | INFO    | 📨 PresaleBot posted 2 whitelisted link(s) - react with 🎟️ to open
12:00:03 | INFO    | 🎯 Shane triggered open for 2 link(s)
12:00:03 | INFO    | 🔗 Opened: https://www.ticketmaster.com/event/abc123
12:00:04 | INFO    | 🔗 Opened: https://www.axs.com/events/xyz789
```

## Notes

- The bot needs Message Content Intent enabled
- Enable Developer Mode in Discord (Settings > Advanced) to copy channel IDs
- Subdomain matching works automatically (e.g., `ticketmaster.com` matches `checkout.ticketmaster.com`)
- Each message's links only open once (prevents double-opens from multiple reactions)
- Custom emojis work too — just use the emoji name without colons
