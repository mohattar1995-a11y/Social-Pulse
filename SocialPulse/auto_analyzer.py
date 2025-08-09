#!/usr/bin/env python3
"""
النظام الآلي لتحليل العملات الرقمية - يعمل 24/7
"""

import asyncio
import logging
import time
import schedule
from datetime import datetime, timedelta

from config import Config
from database import Database
from reddit_collector import RedditCollector
from nitter_scraper import NitterScraper
from twitter_rss_collector import TwitterRSSCollector
from ai_analyzer import AIAnalyzer
from notifier import NotificationService

# إعداد نظام السجلات
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crypto_analyzer.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class AutoCryptoAnalyzer:
    """النظام الآلي لتحليل الأخبار وإرسال التوصيات"""
    
    def __init__(self):
        self.config = Config()
        self.db = Database()
        self.reddit_collector = RedditCollector(self.config)
        self.nitter_scraper = NitterScraper(self.config)
        self.ai_analyzer = AIAnalyzer(self.config)
        self.notifier = NotificationService(self.config)
        
        logger.info("🚀 Auto Crypto Analyzer initialized successfully")
    
    def load_crypto_list(self):
        """تحميل قائمة العملات الرقمية"""
        try:
            with open('crypto_list.txt', 'r', encoding='utf-8') as f:
                cryptos = [line.strip() for line in f.readlines() if line.strip()]
            return cryptos
        except Exception as e:
            logger.error(f"Error loading crypto list: {e}")
            return ['BTC', 'ETH', 'BNB']  # قائمة احتياطية
    
    async def run_analysis_cycle(self):
        """تشغيل دورة تحليل واحدة"""
        try:
            logger.info("🔄 بدء دورة التحليل الآلي")
            start_time = datetime.now()
            
            # تحميل قائمة العملات
            crypto_list = self.load_crypto_list()
            logger.info(f"📋 مراقبة {len(crypto_list)} عملة: {', '.join(crypto_list)}")
            
            # جمع الأخبار من جميع المصادر
            all_news = []
            
            # جمع من Reddit
            try:
                reddit_news = self.reddit_collector.collect_news(crypto_list)
                all_news.extend(reddit_news)
                logger.info(f"📰 تم جمع {len(reddit_news)} خبر من Reddit")
            except Exception as e:
                logger.error(f"❌ فشل جمع أخبار Reddit: {e}")
            
            # جمع من Twitter والمصادر البديلة
            try:
                # محاولة Nitter أولاً
                twitter_news = self.nitter_scraper.collect_institutional_news(crypto_list)
                
                if not twitter_news:
                    # استخدام المصادر البديلة إذا فشل Nitter
                    logger.info("⚠️ Nitter غير متاح، استخدام المصادر البديلة")
                    rss_collector = TwitterRSSCollector(self.config)
                    twitter_news = rss_collector.collect_news(crypto_list)
                
                all_news.extend(twitter_news)
                logger.info(f"🐦 تم جمع {len(twitter_news)} تغريدة مؤسسية")
            except Exception as e:
                logger.error(f"❌ فشل جمع التغريدات: {e}")
            
            logger.info(f"📊 إجمالي الأخبار المجمعة: {len(all_news)}")
            
            # تصفية الأخبار الجديدة (آخر يومين فقط)
            new_news = []
            cutoff_date = datetime.now() - timedelta(days=2)
            
            for news in all_news:
                # فحص التاريخ أولاً
                news_date = news.get('created_at', datetime.now())
                if isinstance(news_date, str):
                    try:
                        news_date = datetime.fromisoformat(news_date.replace('Z', '+00:00'))
                    except:
                        news_date = datetime.now()
                
                # تخطي الأخبار الأقدم من يومين
                if news_date < cutoff_date:
                    continue
                
                # فحص إذا لم تتم معالجة الخبر من قبل
                if not self.db.is_news_processed(news.get('id', ''), news.get('source', '')):
                    new_news.append(news)
            
            logger.info(f"🆕 عدد الأخبار الجديدة للتحليل: {len(new_news)}")
            
            if not new_news:
                logger.info("✅ لا توجد أخبار جديدة للمعالجة")
                return
            
            # تحليل كل خبر جديد
            analyzed_count = 0
            notifications_sent = 0
            
            # تحديد عدد الأخبار للتحليل (حد أقصى 10 لكل دورة)
            max_per_cycle = min(len(new_news), 10)
            
            for i, news_item in enumerate(new_news[:max_per_cycle]):
                try:
                    logger.info(f"🔍 تحليل الخبر {i+1}/{max_per_cycle}: {news_item.get('title', '')[:50]}...")
                    
                    # تحليل المشاعر والتوصية
                    analysis = await self.ai_analyzer.analyze_news(news_item)
                    
                    if analysis:
                        analyzed_count += 1
                        
                        # حفظ النتيجة في قاعدة البيانات
                        self.db.save_analysis_result(
                            news_item.get('id', ''),
                            news_item.get('source', ''),
                            analysis.get('crypto', ''),
                            analysis.get('sentiment', ''),
                            analysis.get('confidence', 0),
                            analysis.get('recommendation', ''),
                            analysis.get('reasoning', '')
                        )
                        
                        # إرسال إشعار إذا كان مستوى الثقة عالي
                        if analysis.get('confidence', 0) >= self.config.min_confidence_threshold:
                            logger.info(f"📢 ثقة عالية ({analysis['confidence']:.1%}) - إرسال إشعار Discord")
                            
                            # إرسال إلى Discord
                            news_with_analysis = news_item.copy()
                            news_with_analysis['analysis'] = analysis
                            
                            success = self.notifier.send_discord_notification(news_with_analysis)
                            if success:
                                notifications_sent += 1
                            
                        # وضع علامة على الخبر كمعالج
                        self.db.mark_news_processed(
                            news_item.get('id', ''), 
                            news_item.get('source', ''),
                            news_item.get('crypto', '')
                        )
                        
                        logger.info(f"✅ تم تحليل وحفظ: {analysis.get('recommendation', 'N/A')} ({analysis.get('confidence', 0):.1%})")
                    
                    # تأخير للحفاظ على حدود API
                    await asyncio.sleep(3)
                    
                except Exception as e:
                    logger.error(f"❌ خطأ في تحليل الخبر: {e}")
                    continue
            
            # ملخص الدورة
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            logger.info(f"✅ اكتملت دورة التحليل في {duration:.1f} ثانية")
            logger.info(f"📈 النتائج: {analyzed_count} تحليل، {notifications_sent} إشعار مُرسل")
            
        except Exception as e:
            logger.error(f"❌ خطأ في دورة التحليل: {e}")
    
    def run_analysis_cycle_sync(self):
        """تشغيل دورة التحليل بشكل متزامن"""
        asyncio.run(self.run_analysis_cycle())
    
    def start_scheduler(self):
        """بدء النظام المجدول للعمل كل 15 دقيقة"""
        logger.info("🚀 بدء تشغيل محلل العملات الرقمية الآلي")
        
        # جدولة التشغيل كل 15 دقيقة
        schedule.every(15).minutes.do(self.run_analysis_cycle_sync)
        
        # تشغيل أول دورة فوراً
        logger.info("⚡ تشغيل الدورة الأولى...")
        self.run_analysis_cycle_sync()
        
        # استمرار تشغيل المجدول
        logger.info("🔄 النظام يعمل الآن - دورة كل 15 دقيقة")
        
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # فحص كل دقيقة
            except KeyboardInterrupt:
                logger.info("🛑 إيقاف محلل العملات الرقمية...")
                break
            except Exception as e:
                logger.error(f"❌ خطأ في المجدول: {e}")
                time.sleep(60)

if __name__ == "__main__":
    analyzer = AutoCryptoAnalyzer()
    analyzer.start_scheduler()