# Discord Link Opener

Watches specified Discord channels for links from whitelisted domains and automatically opens them in your browser.

Built for catching presale links the moment they drop.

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
- Add channel IDs to watch (right-click channel > Copy ID, need Developer Mode enabled)
- Edit the domain whitelist as needed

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

## How It Works

1. Bot connects to Discord and watches specified channels
2. When a message contains URLs, it extracts them
3. URLs are checked against the domain whitelist
4. Matching URLs are opened in your default browser

## Notes

- The bot needs to be in the server and have access to the channels you want to watch
- Enable Developer Mode in Discord (Settings > Advanced) to copy channel IDs
- Subdomain matching works automatically (e.g., `ticketmaster.com` matches `www.ticketmaster.com` and `checkout.ticketmaster.com`)
