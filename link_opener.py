#!/usr/bin/env python3
"""
Discord Link Opener

Watches specified Discord channels for links from whitelisted domains.
Opens them in your browser when someone reacts with the trigger emoji.
"""

import re
import asyncio
import logging
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

import discord
import yaml

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-7s | %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# URL regex pattern
URL_PATTERN = re.compile(
    r'https?://[^\s<>"{}|\\^`\[\]]+'
)


def load_config(config_path: str = "config.yaml") -> dict:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if not path.exists():
        logger.error(f"Config file not found: {config_path}")
        logger.info("Copy config.example.yaml to config.yaml and edit it")
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(path) as f:
        return yaml.safe_load(f)


def is_whitelisted(url: str, whitelist: list[str]) -> bool:
    """Check if URL domain is in the whitelist."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove www. prefix for matching
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Check against whitelist (supports subdomains)
        for allowed in whitelist:
            allowed = allowed.lower()
            if domain == allowed or domain.endswith('.' + allowed):
                return True
        
        return False
    except Exception as e:
        logger.debug(f"Error parsing URL {url}: {e}")
        return False


def extract_urls(text: str) -> list[str]:
    """Extract all URLs from text."""
    return URL_PATTERN.findall(text)


def open_link(url: str, config: dict) -> bool:
    """Open a URL in the browser."""
    try:
        browser_config = config.get('browser', {})
        executable = browser_config.get('executable')
        new_window = browser_config.get('new_window', False)
        
        if executable:
            browser = webbrowser.get(f'"{executable}" %s')
        else:
            browser = webbrowser
        
        # new=1 for new window, new=2 for new tab
        new = 1 if new_window else 2
        browser.open(url, new=new)
        
        logger.info(f"🔗 Opened: {url}")
        return True
    except Exception as e:
        logger.error(f"Failed to open {url}: {e}")
        return False


def emoji_matches(emoji: discord.PartialEmoji | str, trigger: str) -> bool:
    """Check if a reaction emoji matches the trigger."""
    # Handle string emoji (unicode)
    if isinstance(emoji, str):
        return emoji == trigger
    
    # Handle PartialEmoji
    # Check unicode emoji
    if emoji.is_unicode_emoji():
        return str(emoji) == trigger
    
    # Check custom emoji by name
    return emoji.name.lower() == trigger.lower()


class LinkOpenerBot(discord.Client):
    """Discord client that watches for links and opens them on reaction."""
    
    def __init__(self, config: dict):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.reactions = True
        super().__init__(intents=intents)
        
        self.config = config
        self.watch_channels = set(config.get('watch_channels', []))
        self.whitelist = config.get('whitelist', [])
        self.trigger_emoji = config.get('trigger_emoji', '🎟️')
        self.delay = config.get('browser', {}).get('delay', 0.5)
        
        # Track which messages we've already opened links for (prevent double-opens)
        self.opened_messages: set[int] = set()
    
    async def on_ready(self):
        logger.info(f"✅ Logged in as {self.user}")
        logger.info(f"👀 Watching {len(self.watch_channels)} channel(s)")
        logger.info(f"📋 Whitelist: {', '.join(self.whitelist)}")
        logger.info(f"🎯 Trigger emoji: {self.trigger_emoji}")
    
    async def on_message(self, message: discord.Message):
        """Log when whitelisted links are posted (but don't open yet)."""
        # Ignore own messages
        if message.author == self.user:
            return
        
        # Only watch specified channels
        if message.channel.id not in self.watch_channels:
            return
        
        # Extract and check for whitelisted URLs
        urls = extract_urls(message.content)
        whitelisted_urls = [u for u in urls if is_whitelisted(u, self.whitelist)]
        
        if whitelisted_urls:
            logger.info(f"📨 {message.author} posted {len(whitelisted_urls)} whitelisted link(s) - react with {self.trigger_emoji} to open")
    
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        """Open links when trigger emoji is added to a message."""
        # Only watch specified channels
        if payload.channel_id not in self.watch_channels:
            return
        
        # Check if it's the trigger emoji
        if not emoji_matches(payload.emoji, self.trigger_emoji):
            return
        
        # Don't re-open links we've already opened
        if payload.message_id in self.opened_messages:
            logger.debug(f"Already opened links for message {payload.message_id}")
            return
        
        # Fetch the message to get its content
        try:
            channel = self.get_channel(payload.channel_id)
            if not channel:
                channel = await self.fetch_channel(payload.channel_id)
            
            message = await channel.fetch_message(payload.message_id)
        except discord.NotFound:
            logger.warning(f"Message {payload.message_id} not found")
            return
        except discord.Forbidden:
            logger.error(f"No permission to read message {payload.message_id}")
            return
        
        # Extract whitelisted URLs
        urls = extract_urls(message.content)
        whitelisted_urls = [u for u in urls if is_whitelisted(u, self.whitelist)]
        
        if not whitelisted_urls:
            logger.debug(f"No whitelisted URLs in reacted message")
            return
        
        # Mark as opened
        self.opened_messages.add(payload.message_id)
        
        # Get who triggered it
        user = payload.member or await self.fetch_user(payload.user_id)
        logger.info(f"🎯 {user} triggered open for {len(whitelisted_urls)} link(s)")
        
        # Open each link
        for url in whitelisted_urls:
            open_link(url, self.config)
            if len(whitelisted_urls) > 1:
                await asyncio.sleep(self.delay)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Discord Link Opener')
    parser.add_argument('-c', '--config', default='config.yaml', help='Config file path')
    parser.add_argument('-v', '--verbose', action='store_true', help='Enable debug logging')
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Load config
    config = load_config(args.config)
    
    # Set log level from config
    log_level = config.get('log_level', 'INFO')
    logging.getLogger().setLevel(getattr(logging, log_level, logging.INFO))
    
    # Validate config
    if not config.get('discord_token') or config['discord_token'] == 'YOUR_BOT_TOKEN_HERE':
        logger.error("Please set your Discord bot token in config.yaml")
        return 1
    
    if not config.get('watch_channels'):
        logger.error("Please specify at least one channel to watch in config.yaml")
        return 1
    
    if not config.get('whitelist'):
        logger.warning("Whitelist is empty - no links will be opened")
    
    # Run bot
    logger.info("🚀 Starting Discord Link Opener...")
    bot = LinkOpenerBot(config)
    
    try:
        bot.run(config['discord_token'], log_handler=None)
    except discord.LoginFailure:
        logger.error("Invalid Discord token")
        return 1
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    
    return 0


if __name__ == '__main__':
    exit(main())
