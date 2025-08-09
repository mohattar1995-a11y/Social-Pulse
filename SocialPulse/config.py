import os
from typing import Dict, Any

class Config:
    """Configuration class for API keys and settings"""
    
    def __init__(self):
        # API Keys from environment variables
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        self.reddit_client_id = os.getenv("REDDIT_CLIENT_ID", "")
        self.reddit_client_secret = os.getenv("REDDIT_CLIENT_SECRET", "")
        self.reddit_user_agent = os.getenv("REDDIT_USER_AGENT", "CryptoAnalyzer/1.0")
        
        # Twitter API credentials
        self.twitter_bearer_token = os.getenv("TWITTER_BEARER_TOKEN", "")
        self.twitter_api_key = os.getenv("TWITTER_API_KEY", "")
        self.twitter_api_secret = os.getenv("TWITTER_API_SECRET", "")
        self.twitter_access_token = os.getenv("TWITTER_ACCESS_TOKEN", "")
        self.twitter_access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "")
        
        # Notification settings
        self.discord_webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")
        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
        
        # Analysis settings
        self.min_confidence_threshold = float(os.getenv("MIN_CONFIDENCE_THRESHOLD", "0.6"))
        self.max_news_per_cycle = int(os.getenv("MAX_NEWS_PER_CYCLE", "50"))
        
    def validate_config(self) -> Dict[str, bool]:
        """Validate that required configuration is present"""
        validation = {
            "gemini_api": bool(self.gemini_api_key),
            "reddit_api": bool(self.reddit_client_id and self.reddit_client_secret),
            "nitter_scraper": True,  # Nitter scraper لا يحتاج API keys
            "discord_webhook": bool(self.discord_webhook_url),
            "telegram_bot": bool(self.telegram_bot_token and self.telegram_chat_id)
        }
        return validation
    
    def get_missing_config(self) -> list:
        """Get list of missing configuration items"""
        validation = self.validate_config()
        return [key for key, valid in validation.items() if not valid]
