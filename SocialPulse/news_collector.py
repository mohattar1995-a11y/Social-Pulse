import asyncio
import logging
import re
from typing import List, Dict, Any
import requests
import praw
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class NewsCollector:
    """Collects news from Reddit and Twitter APIs"""
    
    def __init__(self, config):
        self.config = config
        self.reddit = None
        self.setup_reddit()
    
    def setup_reddit(self):
        """Initialize Reddit API client"""
        try:
            if self.config.reddit_client_id and self.config.reddit_client_secret:
                self.reddit = praw.Reddit(
                    client_id=self.config.reddit_client_id,
                    client_secret=self.config.reddit_client_secret,
                    user_agent=self.config.reddit_user_agent
                )
                logger.info("Reddit API client initialized")
            else:
                logger.warning("Reddit API credentials not provided")
        except Exception as e:
            logger.error(f"Failed to initialize Reddit API: {e}")
    
    async def collect_reddit_news(self, crypto_list: List[str]) -> List[Dict[str, Any]]:
        """Collect cryptocurrency news from Reddit"""
        news_items = []
        
        if not self.reddit:
            logger.warning("Reddit API not available")
            return news_items
        
        try:
            # Subreddits to monitor
            subreddits = ['cryptocurrency', 'bitcoin', 'ethereum', 'defi', 'altcoin', 'cryptomarkets']
            
            for subreddit_name in subreddits:
                try:
                    subreddit = self.reddit.subreddit(subreddit_name)
                    
                    # Get hot and new posts
                    for submission in subreddit.hot(limit=10):
                        # Check if post mentions any cryptocurrency from our list
                        for crypto in crypto_list:
                            if self._contains_crypto_mention(submission.title + " " + submission.selftext, crypto):
                                news_item = {
                                    'id': f"reddit_{submission.id}",
                                    'source': 'reddit',
                                    'crypto': crypto,
                                    'title': submission.title,
                                    'content': submission.selftext[:1000],  # Limit content length
                                    'url': f"https://reddit.com{submission.permalink}",
                                    'timestamp': datetime.fromtimestamp(submission.created_utc),
                                    'score': submission.score,
                                    'subreddit': subreddit_name
                                }
                                news_items.append(news_item)
                                break
                    
                    # Small delay to respect rate limits
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error collecting from subreddit {subreddit_name}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error collecting Reddit news: {e}")
        
        logger.info(f"Collected {len(news_items)} items from Reddit")
        return news_items
    
    async def collect_twitter_news(self, crypto_list: List[str]) -> List[Dict[str, Any]]:
        """Collect cryptocurrency news from Twitter"""
        news_items = []
        
        if not self.config.twitter_bearer_token:
            logger.warning("Twitter API credentials not provided")
            return news_items
        
        try:
            headers = {
                'Authorization': f'Bearer {self.config.twitter_bearer_token}',
                'Content-Type': 'application/json'
            }
            
            # Search for tweets mentioning cryptocurrencies
            for crypto in crypto_list[:5]:  # Limit to first 5 cryptos to avoid rate limits
                try:
                    # Build search query
                    query = f'"{crypto}" OR "${crypto}" (crypto OR cryptocurrency OR bitcoin) -is:retweet lang:en'
                    
                    # Twitter API v2 search endpoint
                    url = 'https://api.twitter.com/2/tweets/search/recent'
                    params = {
                        'query': query,
                        'max_results': 10,
                        'tweet.fields': 'created_at,public_metrics,context_annotations',
                        'user.fields': 'verified'
                    }
                    
                    response = requests.get(url, headers=headers, params=params)
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        if 'data' in data:
                            for tweet in data['data']:
                                news_item = {
                                    'id': f"twitter_{tweet['id']}",
                                    'source': 'twitter',
                                    'crypto': crypto,
                                    'title': tweet['text'][:100] + "..." if len(tweet['text']) > 100 else tweet['text'],
                                    'content': tweet['text'],
                                    'url': f"https://twitter.com/user/status/{tweet['id']}",
                                    'timestamp': datetime.fromisoformat(tweet['created_at'].replace('Z', '+00:00')),
                                    'metrics': tweet.get('public_metrics', {}),
                                    'retweet_count': tweet.get('public_metrics', {}).get('retweet_count', 0),
                                    'like_count': tweet.get('public_metrics', {}).get('like_count', 0)
                                }
                                news_items.append(news_item)
                    
                    elif response.status_code == 429:
                        logger.warning("Twitter API rate limit reached")
                        break
                    else:
                        logger.error(f"Twitter API error: {response.status_code} - {response.text}")
                    
                    # Delay to respect rate limits
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    logger.error(f"Error collecting Twitter news for {crypto}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error collecting Twitter news: {e}")
        
        logger.info(f"Collected {len(news_items)} items from Twitter")
        return news_items
    
    def _contains_crypto_mention(self, text: str, crypto: str) -> bool:
        """Check if text contains mention of cryptocurrency"""
        text_lower = text.lower()
        crypto_lower = crypto.lower()
        
        # Direct mention
        if crypto_lower in text_lower:
            return True
        
        # Common cryptocurrency symbols and names
        crypto_symbols = {
            'bitcoin': ['btc', '$btc'],
            'ethereum': ['eth', '$eth'],
            'binance coin': ['bnb', '$bnb'],
            'solana': ['sol', '$sol'],
            'ripple': ['xrp', '$xrp'],
            'cardano': ['ada', '$ada'],
            'avalanche': ['avax', '$avax'],
            'polygon': ['matic', '$matic'],
            'chainlink': ['link', '$link'],
            'polkadot': ['dot', '$dot']
        }
        
        if crypto_lower in crypto_symbols:
            for symbol in crypto_symbols[crypto_lower]:
                if symbol in text_lower:
                    return True
        
        return False
