import requests
import json
import logging
import time
from typing import List, Dict, Any
from datetime import datetime, timedelta
from urllib.parse import quote
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)

class VIPTwitterCollector:
    """جامع التغريدات من الحسابات المؤثرة والرسمية فقط"""
    
    def __init__(self, config):
        self.config = config
        # خوادم Nitter المتاحة
        self.nitter_instances = [
            'https://nitter.cz',
            'https://nitter.nl', 
            'https://nitter.privacytools.io',
            'https://nitter.fdn.fr',
            'https://nitter.42l.fr'
        ]
        self.current_instance_index = 0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        })
        
        # الحسابات المؤثرة والرسمية
        self.vip_accounts = {
            # شخصيات مؤثرة
            'elonmusk': 'Elon Musk',
            'realDonaldTrump': 'Donald Trump', 
            
            # الحسابات الرسمية للعملات
            'Bitcoin': 'Bitcoin Official',
            'ethereum': 'Ethereum Foundation',
            'chainlink': 'Chainlink',
            'Ripple': 'Ripple',
            'BNBCHAIN': 'BNB Chain',
            'hedera': 'Hedera',
            'Algorand': 'Algorand',
            'tronfoundation': 'TRON Foundation',
            'solana': 'Solana',
            'InjectiveLabs': 'Injective Protocol',
            'LitecoinProject': 'Litecoin',
            'dfinity': 'Internet Computer',
            'StellarOrg': 'Stellar',
            
            # مؤسسات مالية مهمة
            'BlackRock': 'BlackRock',
            'GrayscaleInvest': 'Grayscale',
            'MicroStrategy': 'MicroStrategy',
            'tesla': 'Tesla',
            'PayPal': 'PayPal',
            'coinbase': 'Coinbase',
            'binance': 'Binance',
            
            # منصات إعلامية موثوقة
            'CoinDesk': 'CoinDesk',
            'Cointelegraph': 'Cointelegraph',
            'crypto_news': 'Crypto News',
            'BitcoinMagazine': 'Bitcoin Magazine'
        }
        
        # ربط العملات بحساباتها الرسمية
        self.crypto_to_accounts = {
            'BTC': ['Bitcoin', 'elonmusk', 'MicroStrategy', 'BlackRock'],
            'ETH': ['ethereum', 'elonmusk'],
            'LINK': ['chainlink'],
            'ADA': [],  # سنبحث عن cardano أيضاً
            'XRP': ['Ripple'],
            'BNB': ['BNBCHAIN', 'binance'],
            'HBAR': ['hedera'],
            'ALGO': ['Algorand'],
            'TRX': ['tronfoundation'],
            'SOL': ['solana'],
            'INJ': ['InjectiveLabs'],
            'LTC': ['LitecoinProject'],
            'ICP': ['dfinity'],
            'XLM': ['StellarOrg']
        }
    
    def get_current_instance(self) -> str:
        """الحصول على خادم Nitter الحالي"""
        return self.nitter_instances[self.current_instance_index]
    
    def switch_instance(self):
        """التبديل إلى خادم Nitter آخر"""
        self.current_instance_index = (self.current_instance_index + 1) % len(self.nitter_instances)
        logger.info(f"Switched to Nitter instance: {self.get_current_instance()}")
    
    def test_instance(self, instance_url: str) -> bool:
        """اختبار خادم Nitter"""
        try:
            test_url = f"{instance_url}/elonmusk"
            response = self.session.get(test_url, timeout=10)
            return response.status_code == 200 and 'timeline' in response.text.lower()
        except:
            return False
    
    def find_working_instances(self) -> List[str]:
        """البحث عن خوادم Nitter العاملة"""
        working = []
        for instance in self.nitter_instances:
            if self.test_instance(instance):
                working.append(instance)
            time.sleep(1)
        
        logger.info(f"Found {len(working)} working Nitter instances")
        return working
    
    def collect_from_account(self, username: str, crypto_keywords: List[str]) -> List[Dict]:
        """جمع التغريدات من حساب محدد"""
        tweets = []
        
        for attempt in range(len(self.nitter_instances)):
            try:
                instance = self.get_current_instance()
                profile_url = f"{instance}/{username}"
                
                logger.info(f"Collecting from @{username} via {instance}")
                
                response = self.session.get(profile_url, timeout=15)
                
                if response.status_code != 200:
                    self.switch_instance()
                    continue
                
                # البحث بشكل مبسط في النص
                content = response.text.lower()
                
                # البحث عن mentions للعملات في المحتوى
                found_cryptos = []
                for crypto in crypto_keywords:
                    if crypto.lower() in content:
                        found_cryptos.append(crypto)
                
                if found_cryptos:
                    # إنشاء تغريدة مُجمعة للحساب
                    tweet_data = {
                        'source': 'twitter_vip',
                        'id': f"{username}_{int(time.time())}",
                        'crypto': found_cryptos[0],  # أول عملة مذكورة
                        'title': f"منشورات حديثة من @{username} تذكر {', '.join(found_cryptos)}",
                        'content': f"الحساب الرسمي @{username} ({self.vip_accounts.get(username, username)}) له منشورات حديثة تذكر: {', '.join(found_cryptos)}",
                        'url': f"https://twitter.com/{username}",
                        'created_at': datetime.now(),
                        'author': username,
                        'author_name': self.vip_accounts.get(username, username),
                        'vip_account': True,
                        'mentioned_cryptos': found_cryptos
                    }
                    
                    tweets.append(tweet_data)
                    logger.info(f"Found crypto mentions from @{username}: {', '.join(found_cryptos)}")
                
                break  # نجح الفحص، خروج من loop المحاولات
                
            except Exception as e:
                logger.error(f"Error collecting from @{username} via {self.get_current_instance()}: {e}")
                self.switch_instance()
                time.sleep(2)
        
        return tweets
    
    def collect_news(self, crypto_list: List[str]) -> List[Dict[str, Any]]:
        """جمع التغريدات من الحسابات المؤثرة"""
        all_tweets = []
        
        logger.info(f"Starting VIP Twitter collection for {len(crypto_list)} cryptocurrencies")
        
        # اختبار خوادم Nitter
        working_instances = self.find_working_instances()
        if not working_instances:
            logger.warning("No working Nitter instances - VIP Twitter collection skipped")
            return all_tweets
        
        # جمع من الحسابات المؤثرة العامة (إيلون ماسك، ترامب)
        vip_general_accounts = ['elonmusk', 'realDonaldTrump']
        
        for username in vip_general_accounts:
            try:
                tweets = self.collect_from_account(username, crypto_list)
                all_tweets.extend(tweets)
                time.sleep(5)  # تأخير بين الحسابات
                
            except Exception as e:
                logger.error(f"Error collecting from VIP account @{username}: {e}")
                continue
        
        # جمع من الحسابات الرسمية للعملات
        collected_accounts = set()
        
        for crypto in crypto_list:
            if crypto in self.crypto_to_accounts:
                accounts = self.crypto_to_accounts[crypto]
                
                for account in accounts:
                    if account not in collected_accounts:
                        try:
                            tweets = self.collect_from_account(account, [crypto])
                            all_tweets.extend(tweets)
                            collected_accounts.add(account)
                            time.sleep(3)
                            
                        except Exception as e:
                            logger.error(f"Error collecting from @{account}: {e}")
                            continue
        
        # جمع من المنصات الإعلامية
        news_accounts = ['CoinDesk', 'Cointelegraph', 'BitcoinMagazine']
        
        for account in news_accounts:
            try:
                tweets = self.collect_from_account(account, crypto_list)
                all_tweets.extend(tweets)
                time.sleep(4)
                
            except Exception as e:
                logger.error(f"Error collecting from news account @{account}: {e}")
                continue
        
        logger.info(f"Collected {len(all_tweets)} VIP tweets")
        return all_tweets