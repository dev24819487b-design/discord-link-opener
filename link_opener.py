#!/usr/bin/env python3
"""
Discord Link Opener

Watches specified Discord channels for links from whitelisted domains
and automatically opens them in your browser.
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


class LinkOpenerBot(discord.Client):
    """Discord client that watches for links and opens them."""
    
    def __init__(self, config: dict):
        # We only need to see message content
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        
        self.config = config
        self.watch_channels = set(config.get('watch_channels', []))
        self.whitelist = config.get('whitelist', [])
        self.delay = config.get('browser', {}).get('delay', 0.5)
    
    async def on_ready(self):
        logger.info(f"✅ Logged in as {self.user}")
        logger.info(f"👀 Watching {len(self.watch_channels)} channel(s)")
        logger.info(f"📋 Whitelist: {', '.join(self.whitelist)}")
    
    async def on_message(self, message: discord.Message):
        # Ignore own messages
        if message.author == self.user:
            return
        
        # Only watch specified channels
        if message.channel.id not in self.watch_channels:
            return
        
        # Extract URLs from message
        urls = extract_urls(message.content)
        if not urls:
            return
        
        # Filter to whitelisted domains
        whitelisted_urls = [u for u in urls if is_whitelisted(u, self.whitelist)]
        
        if not whitelisted_urls:
            logger.debug(f"No whitelisted URLs in message from {message.author}")
            return
        
        logger.info(f"📨 {message.author} posted {len(whitelisted_urls)} whitelisted link(s)")
        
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
