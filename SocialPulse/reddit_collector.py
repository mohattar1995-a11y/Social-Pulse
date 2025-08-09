import praw
import logging
from typing import List, Dict
from datetime import datetime, timedelta
import time
# Import removed - using config object instead

class RedditCollector:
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
                logging.info("Reddit API client initialized")
            else:
                logging.warning("Reddit API credentials not provided")
        except Exception as e:
            logging.error(f"Failed to initialize Reddit API: {e}")
        # تركيز على subreddits موثوقة ومتوفرة للأخبار المؤسسية
        self.subreddits = ['CryptoCurrency', 'Bitcoin', 'ethereum']
        
    def collect_news(self, crypto_list: List[str]) -> List[Dict]:
        """Collect news from Reddit for specified cryptocurrencies"""
        all_news = []
        
        if not self.reddit:
            logging.warning("Reddit API not available")
            return all_news
        
        try:
            for subreddit_name in self.subreddits:
                try:
                    subreddit = self.reddit.subreddit(subreddit_name)
                    
                    # Get hot posts for institutional news only
                    for submission in subreddit.hot(limit=15):
                        # Check if post is recent (within 2 days only)
                        post_time = datetime.fromtimestamp(submission.created_utc)
                        if post_time < datetime.now() - timedelta(days=2):  # Only posts from last 2 days
                            continue
                        
                        # فلترة للأخبار المؤسسية فقط - تجنب الآراء الشخصية
                        title_text = submission.title.lower()
                        post_text = (submission.selftext or '').lower()
                        full_text = f"{title_text} {post_text}"
                        
                        # كلمات مفتاحية للأخبار المؤسسية
                        institutional_keywords = [
                            'company', 'corporation', 'announces', 'partnership', 'investment', 
                            'fund', 'etf', 'sec', 'regulation', 'adoption', 'launch', 'official',
                            'institution', 'bank', 'government', 'treasury', 'reserve'
                        ]
                        
                        # تجنب المنشورات الشخصية
                        personal_keywords = ['i think', 'my opinion', 'what do you think', 'hodl', 'moon', 'diamond hands']
                        
                        # فحص إذا كان المنشور يحتوي على أخبار مؤسسية
                        has_institutional_content = any(keyword in full_text for keyword in institutional_keywords)
                        has_personal_content = any(keyword in full_text for keyword in personal_keywords)
                        
                        # تخطي المحتوى الشخصي
                        if has_personal_content and not has_institutional_content:
                            continue
                        
                        for crypto in crypto_list:
                            crypto_lower = crypto.lower()
                            if crypto_lower in full_text and (has_institutional_content or submission.score > 50):
                                news_item = {
                                    'source': 'reddit',
                                    'id': submission.id,
                                    'crypto': crypto,
                                    'title': submission.title,
                                    'content': submission.selftext or submission.title,
                                    'url': f"https://reddit.com{submission.permalink}",
                                    'created_at': post_time,
                                    'score': submission.score,
                                    'subreddit': subreddit_name
                                }
                                all_news.append(news_item)
                                logging.debug(f"Found Reddit post for {crypto}: {submission.title[:50]}...")
                    
                    # Add small delay to respect rate limits
                    time.sleep(1)
                    
                except Exception as e:
                    logging.error(f"Error collecting from subreddit {subreddit_name}: {e}")
                    continue
                    
        except Exception as e:
            logging.error(f"Error initializing Reddit API: {e}")
        
        logging.info(f"Collected {len(all_news)} Reddit posts")
        return all_news
    
    def get_post_comments(self, submission_id: str, limit: int = 10) -> List[str]:
        """Get comments from a specific post for additional context"""
        try:
            submission = self.reddit.submission(id=submission_id)
            submission.comments.replace_more(limit=0)
            
            comments = []
            for comment in submission.comments.list()[:limit]:
                if hasattr(comment, 'body') and comment.body and len(str(comment.body)) > 10:
                    comments.append(str(comment.body))
            
            return comments
        except Exception as e:
            logging.error(f"Error getting comments for {submission_id}: {e}")
            return []
