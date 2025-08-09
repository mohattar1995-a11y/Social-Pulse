import asyncio
import logging
import time
import schedule
from datetime import datetime
from typing import List

from config import Config
from reddit_collector import RedditCollector
from nitter_scraper import NitterScraper
from ai_analyzer import AIAnalyzer
from notifier import NotificationService
from database import Database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crypto_analyzer.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class CryptoNewsAnalyzer:
    def __init__(self):
        self.config = Config()
        self.db = Database()
        self.reddit_collector = RedditCollector(self.config)
        self.nitter_scraper = NitterScraper(self.config)
        self.ai_analyzer = AIAnalyzer(self.config)
        self.notification_service = NotificationService(self.config)
        
    def load_crypto_list(self) -> List[str]:
        """Load cryptocurrency list from file"""
        try:
            with open('crypto_list.txt', 'r', encoding='utf-8') as f:
                cryptos = [line.strip() for line in f.readlines() if line.strip()]
            logger.info(f"Loaded {len(cryptos)} cryptocurrencies: {cryptos}")
            return cryptos
        except FileNotFoundError:
            logger.error("crypto_list.txt not found. Creating default file.")
            default_cryptos = ['Bitcoin', 'Ethereum', 'BNB', 'Solana', 'XRP']
            with open('crypto_list.txt', 'w', encoding='utf-8') as f:
                for crypto in default_cryptos:
                    f.write(f"{crypto}\n")
            return default_cryptos
        except Exception as e:
            logger.error(f"Error loading crypto list: {e}")
            return ['Bitcoin', 'Ethereum']  # Fallback
    
    async def analyze_news_cycle(self):
        """Main analysis cycle - runs every 15 minutes"""
        try:
            logger.info("Starting news analysis cycle...")
            
            # Load current cryptocurrency list
            crypto_list = self.load_crypto_list()
            
            # Collect news from all sources
            all_news = []
            
            # Collect from Reddit
            reddit_news = self.reddit_collector.collect_news(crypto_list)
            all_news.extend(reddit_news)
            
            # Collect from Twitter via Nitter
            twitter_news = self.nitter_scraper.collect_news(crypto_list)
            all_news.extend(twitter_news)
            
            logger.info(f"Collected {len(all_news)} total news items")
            
            # Filter out already processed news
            new_news = []
            for news_item in all_news:
                if not self.db.is_news_processed(news_item['id'], news_item['source']):
                    new_news.append(news_item)
                    self.db.mark_news_processed(news_item['id'], news_item['source'], news_item.get('crypto', ''))
            
            logger.info(f"Found {len(new_news)} new news items to analyze")
            
            # Analyze each new news item
            for news_item in new_news:
                try:
                    # Analyze sentiment and generate recommendation
                    analysis = await self.ai_analyzer.analyze_news(news_item)
                    
                    if analysis and analysis['confidence'] > self.config.min_confidence_threshold:  # Only send high-confidence analyses
                        # Send notifications
                        await self.notification_service.send_recommendation(news_item, analysis)
                        
                        # Save to database
                        self.db.save_analysis_result(
                            news_item['id'], news_item['source'], analysis['crypto'],
                            analysis['sentiment'], analysis['confidence'], 
                            analysis['recommendation'], analysis['reasoning']
                        )
                        
                        logger.info(f"Sent recommendation for {news_item['crypto']}: {analysis['recommendation']}")
                    
                    # Small delay to respect API limits
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error analyzing news item {news_item['id']}: {e}")
                    continue
            
            logger.info("News analysis cycle completed")
            
        except Exception as e:
            logger.error(f"Error in news analysis cycle: {e}")
    
    def run_analysis_cycle(self):
        """Wrapper to run async analysis cycle"""
        asyncio.run(self.analyze_news_cycle())
    
    def start_scheduler(self):
        """Start the scheduled analysis cycles"""
        logger.info("Starting cryptocurrency news analyzer...")
        
        # Schedule analysis every 15 minutes
        schedule.every(15).minutes.do(self.run_analysis_cycle)
        
        # Run initial analysis
        self.run_analysis_cycle()
        
        # Keep the scheduler running
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except KeyboardInterrupt:
                logger.info("Shutting down cryptocurrency news analyzer...")
                break
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                time.sleep(60)  # Wait before retrying

if __name__ == "__main__":
    analyzer = CryptoNewsAnalyzer()
    analyzer.start_scheduler()
