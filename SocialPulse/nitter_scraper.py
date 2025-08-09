import requests
import json
import logging
import time
from typing import List, Dict, Any
from datetime import datetime, timedelta
from urllib.parse import quote, urljoin
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)

class NitterScraper:
    """Scraper for collecting tweets using Nitter instances"""
    
    def __init__(self, config):
        self.config = config
        # قائمة بخوادم Nitter المتاحة - محدثة 2025
        self.nitter_instances = [
            'https://nitter.net',
            'https://nitter.it',
            'https://nitter.unixfox.eu',
            'https://nitter.poast.org',
            'https://nitter.privacydev.net',
            'https://nitter.1d4.us',
            'https://nitter.kavin.rocks',
            'https://nitter.fdn.fr'
        ]
        self.current_instance_index = 0
        self.session = requests.Session()
        # إضافة headers لتجنب blocking
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
    
    def get_current_instance(self) -> str:
        """الحصول على خادم Nitter الحالي"""
        return self.nitter_instances[self.current_instance_index]
    
    def switch_instance(self):
        """التبديل إلى خادم Nitter آخر"""
        self.current_instance_index = (self.current_instance_index + 1) % len(self.nitter_instances)
        logger.info(f"Switched to Nitter instance: {self.get_current_instance()}")
    
    def collect_news(self, crypto_list: List[str]) -> List[Dict[str, Any]]:
        """جمع التغريدات عن العملات الرقمية"""
        all_tweets = []
        
        logger.info(f"Starting Twitter collection via Nitter for {len(crypto_list)} cryptocurrencies")
        
        # تحقق من توفر خوادم Nitter أولاً
        working_instances = self.find_working_instances()
        
        if not working_instances:
            logger.warning("No working Nitter instances found - Twitter collection skipped")
            return all_tweets
        
        for crypto in crypto_list[:5]:  # حد أقصى 5 عملات لتوفير الوقت
            try:
                tweets = self.search_crypto_tweets(crypto, max_tweets=5)  # حد أقصى 5 تغريدات لكل عملة
                all_tweets.extend(tweets)
                
                # تأخير قصير لتجنب rate limiting
                time.sleep(3)
                
            except Exception as e:
                logger.error(f"Error collecting tweets for {crypto}: {e}")
                continue
        
        logger.info(f"Collected {len(all_tweets)} tweets from Nitter")
        return all_tweets
    
    def collect_institutional_news(self, crypto_list: List[str]) -> List[Dict[str, Any]]:
        """جمع الأخبار المؤسسية فقط من Twitter"""
        institutional_tweets = []
        
        # كلمات مفتاحية للأخبار المؤسسية 
        institutional_keywords = [
            'announces', 'partnership', 'investment', 'adopts', 'launches',
            'company', 'corporation', 'fund', 'etf', 'sec', 'regulation',
            'official', 'government', 'treasury', 'bank', 'institution'
        ]
        
        logger.info(f"Collecting institutional crypto news for {len(crypto_list)} cryptocurrencies")
        
        # جمع الأخبار العادية أولاً
        all_tweets = self.collect_news(crypto_list)
        
        # فلترة للأخبار المؤسسية فقط
        for tweet in all_tweets:
            content_lower = (tweet.get('content', '') + ' ' + tweet.get('title', '')).lower()
            
            # تحقق من وجود كلمات مؤسسية
            has_institutional = any(keyword in content_lower for keyword in institutional_keywords)
            
            if has_institutional:
                tweet['institutional_news'] = True
                institutional_tweets.append(tweet)
        
        logger.info(f"Filtered to {len(institutional_tweets)} institutional tweets")
        return institutional_tweets
    
    def find_working_instances(self) -> List[str]:
        """العثور على خوادم Nitter العاملة"""
        working = []
        for instance in self.nitter_instances[:3]:  # اختبار أول 3 خوادم فقط
            try:
                response = self.session.get(f"{instance}/", timeout=5)
                if response.status_code == 200:
                    working.append(instance)
                    if len(working) >= 2:  # كافي وجود 2 خوادم عاملة
                        break
            except:
                continue
        return working
    
    def search_crypto_tweets(self, crypto: str, max_tweets: int = 20) -> List[Dict[str, Any]]:
        """البحث عن تغريدات خاصة بعملة رقمية معينة"""
        tweets = []
        
        # إنشاء استعلامات بحث مختلفة
        search_queries = [
            f"#{crypto}",
            f"${crypto}",
            f"{crypto} crypto",
            f"{crypto} price"
        ]
        
        for query in search_queries[:2]:  # استخدام أول استعلامين لتوفير الوقت
            try:
                query_tweets = self.scrape_search_results(query, crypto, max_tweets // 2)
                tweets.extend(query_tweets)
                
                if len(tweets) >= max_tweets:
                    break
                    
                time.sleep(1)  # تأخير قصير بين الاستعلامات
                
            except Exception as e:
                logger.error(f"Error searching for {query}: {e}")
                continue
        
        return tweets[:max_tweets]
    
    def scrape_search_results(self, query: str, crypto: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """استخراج نتائج البحث من Nitter"""
        tweets = []
        max_retries = len(self.nitter_instances)
        
        # جرب طرق بحث مختلفة
        search_methods = [
            f"/search?f=tweets&q={quote(query)}",  # بحث عادي
            f"/{query.lower()}",  # صفحة المستخدم مباشرة إذا كان username
            f"/search?f=tweets&q={quote(f'#{crypto}')}",  # بحث بالهاشتاغ
        ]
        
        for attempt in range(max_retries):
            try:
                base_url = self.get_current_instance()
                
                # جرب كل طريقة بحث
                for search_method in search_methods:
                    search_url = f"{base_url}{search_method}"
                    logger.debug(f"Searching Nitter: {search_url}")
                    
                    response = self.session.get(search_url, timeout=15)
                    if response.status_code != 200:
                        continue
                    
                    soup = BeautifulSoup(response.content, 'html.parser')
                    tweet_containers = soup.find_all('div', class_='timeline-item')
                    
                    logger.info(f"Found {len(tweet_containers)} tweet containers on {search_url}")
                    
                    for container in tweet_containers[:max_results]:
                        try:
                            tweet_data = self.extract_tweet_data(container, crypto)
                            if tweet_data:
                                tweets.append(tweet_data)
                                logger.debug(f"Extracted tweet: {tweet_data.get('title', '')[:50]}")
                        except Exception as e:
                            logger.debug(f"Error extracting tweet data: {e}")
                            continue
                    
                    if tweets:
                        logger.info(f"Successfully found {len(tweets)} tweets for {query}")
                        return tweets[:max_results]
                
            except requests.RequestException as e:
                logger.warning(f"Request failed for {self.get_current_instance()}: {e}")
                self.switch_instance()
                time.sleep(2)
                continue
            
            except Exception as e:
                logger.error(f"Unexpected error scraping {query}: {e}")
                self.switch_instance()
                continue
        
        logger.warning(f"No tweets found for {query} after {max_retries} attempts")
        return tweets
    
    def extract_tweet_data(self, container, crypto: str) -> Dict[str, Any]:
        """استخراج بيانات التغريدة من HTML"""
        try:
            # البحث عن عناصر التغريدة
            tweet_content_elem = container.find('div', class_='tweet-content')
            if not tweet_content_elem:
                return None
            
            # النص
            content = tweet_content_elem.get_text(strip=True)
            if not content or len(content) < 10:
                return None
            
            # اسم المستخدم والمعرف
            username_elem = container.find('a', class_='username')
            username = username_elem.get_text(strip=True) if username_elem else "unknown"
            
            # الرابط
            tweet_link_elem = container.find('a', class_='tweet-link')
            if tweet_link_elem and tweet_link_elem.get('href'):
                tweet_url = urljoin(self.get_current_instance(), tweet_link_elem['href'])
                # تحويل إلى رابط Twitter الأصلي
                tweet_url = tweet_url.replace(self.get_current_instance(), 'https://twitter.com')
            else:
                tweet_url = f"https://twitter.com/{username}"
            
            # الوقت
            time_elem = container.find('span', class_='tweet-date')
            if time_elem:
                tweet_time_str = time_elem.get('title', '')
                try:
                    # محاولة تحويل التاريخ
                    tweet_time = datetime.now()  # افتراضي
                    if tweet_time_str:
                        # فحص إذا كانت التغريدة أقدم من يومين
                        if any(word in tweet_time_str.lower() for word in ['day', 'days', 'week', 'month', 'year']):
                            # إذا كان النص يحتوي على هذه الكلمات، فهي قديمة
                            return None
                    tweet_time = tweet_time_str
                except:
                    tweet_time = datetime.now().isoformat()
            else:
                tweet_time = datetime.now().isoformat()
            
            # إنشاء معرف فريد
            tweet_id = f"nitter_{hash(content + username + tweet_time) % 1000000}"
            
            return {
                'id': tweet_id,
                'title': content[:100] + "..." if len(content) > 100 else content,
                'content': content,
                'crypto': crypto,
                'username': username,
                'url': tweet_url,
                'source': 'twitter',
                'created_at': tweet_time,
                'platform': 'nitter'
            }
            
        except Exception as e:
            logger.debug(f"Error extracting tweet data: {e}")
            return None
    
    def test_connection(self) -> Dict[str, Any]:
        """اختبار الاتصال بخوادم Nitter"""
        results = {}
        
        for instance in self.nitter_instances:
            try:
                response = self.session.get(f"{instance}/elonmusk", timeout=10)
                if response.status_code == 200:
                    results[instance] = "متاح"
                else:
                    results[instance] = f"خطأ {response.status_code}"
            except Exception as e:
                results[instance] = f"غير متاح: {str(e)[:50]}"
        
        return results
    
    def get_trending_crypto_tweets(self) -> List[Dict[str, Any]]:
        """جمع التغريدات الشائعة عن العملات الرقمية"""
        trending_queries = [
            "#Bitcoin", "#BTC", "#Ethereum", "#ETH", 
            "#crypto", "#cryptocurrency", "#DeFi"
        ]
        
        all_tweets = []
        
        for query in trending_queries[:3]:  # أول 3 استعلامات فقط
            try:
                tweets = self.scrape_search_results(query, "crypto", max_results=5)
                all_tweets.extend(tweets)
                time.sleep(2)
            except Exception as e:
                logger.error(f"Error getting trending tweets for {query}: {e}")
                continue
        
        return all_tweets