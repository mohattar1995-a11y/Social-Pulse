import tweepy
import logging
from typing import List, Dict
from datetime import datetime, timedelta
import time
# Import removed - using config object instead

class TwitterCollector:
    def __init__(self, config):
        self.config = config
        self.client = None
        self.setup_twitter()
    
    def setup_twitter(self):
        """Initialize Twitter API client"""
        try:
            if self.config.twitter_bearer_token:
                self.client = tweepy.Client(bearer_token=self.config.twitter_bearer_token)
                logging.info("Twitter API client initialized")
            else:
                logging.warning("Twitter Bearer Token not provided, Twitter collection disabled")
        except Exception as e:
            logging.error(f"Failed to initialize Twitter API: {e}")
    
    def collect_news(self, crypto_list: List[str]) -> List[Dict]:
        """Collect news from Twitter for specified cryptocurrencies"""
        if not self.client:
            return []
            
        all_news = []
        
        try:
            for crypto in crypto_list:
                try:
                    # Create search query
                    query = f'"{crypto}" OR "#{crypto}" -is:retweet lang:en'
                    
                    # Calculate time range  
                    since_time = datetime.now() - timedelta(hours=24)  # 24 hour lookback
                    
                    # Search tweets
                    tweets = tweepy.Paginator(
                        self.client.search_recent_tweets,
                        query=query,
                        tweet_fields=['created_at', 'public_metrics', 'context_annotations'],
                        max_results=100,
                        start_time=since_time
                    ).flatten(limit=200)
                    
                    for tweet in tweets:
                        try:
                            news_item = {
                                'source': 'twitter',
                                'id': tweet.id,
                                'crypto': crypto,
                                'title': tweet.text[:100] + '...' if len(tweet.text) > 100 else tweet.text,
                                'content': tweet.text,
                                'url': f"https://twitter.com/user/status/{tweet.id}",
                                'created_at': tweet.created_at,
                                'retweet_count': tweet.public_metrics['retweet_count'] if tweet.public_metrics else 0,
                                'like_count': tweet.public_metrics['like_count'] if tweet.public_metrics else 0
                            }
                            all_news.append(news_item)
                            logging.debug(f"Found Twitter post for {crypto}: {tweet.text[:50]}...")
                            
                        except Exception as e:
                            logging.error(f"Error processing tweet {tweet.id}: {e}")
                            continue
                    
                    # Add delay to respect rate limits
                    time.sleep(2)
                    
                except Exception as e:
                    logging.error(f"Error collecting Twitter data for {crypto}: {e}")
                    continue
                    
        except Exception as e:
            logging.error(f"Error with Twitter API: {e}")
        
        logging.info(f"Collected {len(all_news)} Twitter posts")
        return all_news
