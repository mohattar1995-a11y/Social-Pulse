from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import sqlite3
import os
import logging
from datetime import datetime, timedelta
from config import Config
from database import Database
import threading
import asyncio
from main import CryptoNewsAnalyzer

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'crypto-analyzer-secret-key-2024')

# Initialize components
config = Config()
db = Database()

# Global analyzer instance
analyzer = None
analyzer_thread = None

@app.route('/')
def dashboard():
    """Main dashboard showing system status and recent analysis"""
    try:
        # Get system statistics
        stats = db.get_statistics()
        
        # Get recent analysis results
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT crypto, recommendation, confidence, sentiment, reasoning, analyzed_at
                FROM analysis_results 
                ORDER BY analyzed_at DESC 
                LIMIT 20
            """)
            recent_analyses = cursor.fetchall()
        
        # Get configuration status
        config_status = config.validate_config()
        missing_config = config.get_missing_config()
        
        # Load current crypto list
        try:
            with open('crypto_list.txt', 'r', encoding='utf-8') as f:
                crypto_list = [line.strip() for line in f.readlines() if line.strip()]
        except FileNotFoundError:
            crypto_list = []
        
        return render_template('index.html', 
                             stats=stats,
                             recent_analyses=recent_analyses,
                             config_status=config_status,
                             missing_config=missing_config,
                             crypto_list=crypto_list,
                             analyzer_running=analyzer_thread and analyzer_thread.is_alive())
    
    except Exception as e:
        logging.error(f"Dashboard error: {e}")
        flash(f'خطأ في تحميل لوحة المراقبة: {e}', 'error')
        return render_template('index.html', stats={}, recent_analyses=[], config_status={}, missing_config=[], crypto_list=[], analyzer_running=False)

@app.route('/api/stats')
def api_stats():
    """API endpoint for system statistics"""
    try:
        stats = db.get_statistics()
        
        # Add system status
        stats['system_status'] = {
            'analyzer_running': analyzer_thread and analyzer_thread.is_alive(),
            'database_connected': True,
            'last_update': datetime.now().isoformat()
        }
        
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/recent_analyses')
def api_recent_analyses():
    """API endpoint for recent analyses"""
    try:
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT crypto, recommendation, confidence, sentiment, reasoning, analyzed_at
                FROM analysis_results 
                ORDER BY analyzed_at DESC 
                LIMIT 50
            """)
            
            analyses = []
            for row in cursor.fetchall():
                analyses.append({
                    'crypto': row[0],
                    'recommendation': row[1],
                    'confidence': row[2],
                    'sentiment': row[3],
                    'reasoning': row[4],
                    'analyzed_at': row[5]
                })
            
            return jsonify(analyses)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/crypto-list', methods=['GET', 'POST'])
def manage_crypto_list():
    """Manage cryptocurrency list"""
    if request.method == 'POST':
        try:
            crypto_list_text = request.form.get('crypto_list', '')
            crypto_list = [line.strip() for line in crypto_list_text.split('\n') if line.strip()]
            
            # Save to file
            with open('crypto_list.txt', 'w', encoding='utf-8') as f:
                for crypto in crypto_list:
                    f.write(f"{crypto}\n")
            
            flash(f'تم تحديث قائمة العملات الرقمية بنجاح. العدد الجديد: {len(crypto_list)}', 'success')
            
        except Exception as e:
            flash(f'خطأ في تحديث قائمة العملات: {e}', 'error')
    
    # Load current list
    try:
        with open('crypto_list.txt', 'r', encoding='utf-8') as f:
            crypto_list = f.read()
    except FileNotFoundError:
        crypto_list = ""
    
    return render_template('crypto_list.html', crypto_list=crypto_list)

@app.route('/api/logs')
def api_logs():
    """API endpoint for recent system logs"""
    try:
        with sqlite3.connect(db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT level, message, created_at
                FROM system_logs 
                ORDER BY created_at DESC 
                LIMIT 100
            """)
            
            logs = []
            for row in cursor.fetchall():
                logs.append({
                    'level': row[0],
                    'message': row[1],
                    'created_at': row[2]
                })
            
            return jsonify(logs)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/start_analyzer', methods=['POST'])
def start_analyzer():
    """Start the news analyzer"""
    global analyzer, analyzer_thread
    
    try:
        if analyzer_thread and analyzer_thread.is_alive():
            return jsonify({'error': 'المحلل يعمل بالفعل'}), 400
        
        analyzer = CryptoNewsAnalyzer()
        analyzer_thread = threading.Thread(target=analyzer.start_scheduler, daemon=True)
        analyzer_thread.start()
        
        return jsonify({'message': 'تم بدء تشغيل المحلل بنجاح'})
    
    except Exception as e:
        return jsonify({'error': f'خطأ في بدء تشغيل المحلل: {e}'}), 500

@app.route('/api/stop_analyzer', methods=['POST'])
def stop_analyzer():
    """Stop the news analyzer"""
    global analyzer_thread
    
    try:
        if not analyzer_thread or not analyzer_thread.is_alive():
            return jsonify({'error': 'المحلل غير مشغل'}), 400
        
        # Note: In a production environment, you would implement proper shutdown mechanism
        return jsonify({'message': 'لا يمكن إيقاف المحلل من الواجهة. استخدم إشارة النظام لإيقافه.'})
    
    except Exception as e:
        return jsonify({'error': f'خطأ في إيقاف المحلل: {e}'}), 500

@app.route('/config')
def config_page():
    """Configuration status page"""
    config_status = config.validate_config()
    missing_config = config.get_missing_config()
    
    return render_template('config.html', 
                         config_status=config_status, 
                         missing_config=missing_config)

@app.route('/api/test_reddit', methods=['POST'])
def test_reddit():
    """Test Reddit integration"""
    try:
        if not (config.reddit_client_id and config.reddit_client_secret):
            return jsonify({"status": "error", "message": "Reddit API credentials not configured"})
        
        from reddit_collector import RedditCollector
        reddit_collector = RedditCollector(config)
        
        if not reddit_collector.reddit:
            return jsonify({"status": "error", "message": "Failed to initialize Reddit API"})
        
        # Test with sample crypto list
        test_cryptos = ["Bitcoin", "Ethereum", "BTC", "ETH"]
        news_items = reddit_collector.collect_news(test_cryptos)
        
        return jsonify({
            "status": "success", 
            "message": f"Successfully collected {len(news_items)} news items from Reddit",
            "count": len(news_items),
            "sample_news": [
                {
                    "title": item["title"][:80] + "..." if len(item["title"]) > 80 else item["title"],
                    "crypto": item["crypto"],
                    "subreddit": item.get("subreddit", "unknown"),
                    "url": item["url"]
                }
                for item in news_items[:5]
            ] if news_items else []
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/test_nitter', methods=['POST'])
def test_nitter():
    """Test Nitter Twitter scraper"""
    try:
        from nitter_scraper import NitterScraper
        nitter_scraper = NitterScraper(config)
        
        # Test connection to Nitter instances
        connection_test = nitter_scraper.test_connection()
        
        # Test collecting tweets
        test_cryptos = ["Bitcoin", "BTC", "Ethereum", "ETH"]
        tweets = nitter_scraper.collect_news(test_cryptos)
        
        # اختبار سريع للخوادم العاملة
        working_instances = nitter_scraper.find_working_instances()
        
        if not working_instances:
            return jsonify({
                "status": "warning",
                "message": "لا توجد خوادم Nitter متاحة حالياً. هذا أمر شائع بسبب حجب Twitter لخوادم Nitter.",
                "count": 0,
                "instances_status": connection_test,
                "note": "سيتم المحاولة مرة أخرى في الدورة القادمة عندما تصبح الخوادم متاحة"
            })
        
        return jsonify({
            "status": "success",
            "message": f"Successfully collected {len(tweets)} tweets via Nitter",
            "count": len(tweets),
            "working_instances": len(working_instances),
            "instances_status": connection_test,
            "sample_tweets": [
                {
                    "title": tweet["title"][:80] + "..." if len(tweet["title"]) > 80 else tweet["title"],
                    "crypto": tweet["crypto"],
                    "username": tweet.get("username", "unknown"),
                    "url": tweet["url"]
                }
                for tweet in tweets[:5]
            ] if tweets else []
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/test_discord', methods=['POST'])
def test_discord():
    """Test Discord webhook notification"""
    try:
        from notifier import NotificationService
        notification_service = NotificationService(config)
        
        # إنشاء رسالة اختبار
        test_message = {
            'title': 'اختبار إشعارات Discord',
            'content': 'هذه رسالة اختبار من محلل العملات الرقمية',
            'analysis': {
                'sentiment': 'positive',
                'confidence': 0.85,
                'recommendation': 'Buy',
                'reasoning': 'اختبار النظام - كل شيء يعمل بشكل مثالي!'
            },
            'crypto': 'Bitcoin',
            'source': 'test',
            'url': 'https://example.com'
        }
        
        # إرسال الإشعار
        success = notification_service.send_discord_notification(test_message)
        
        if success:
            return jsonify({
                "status": "success",
                "message": "تم إرسال رسالة اختبار بنجاح إلى Discord!"
            })
        else:
            return jsonify({
                "status": "error", 
                "message": "فشل في إرسال الرسالة. تحقق من صحة webhook URL"
            })
            
    except Exception as e:
        return jsonify({"status": "error", "message": f"خطأ: {str(e)}"}), 500

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    # Initialize logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Run Flask app
    app.run(host='0.0.0.0', port=5000, debug=False)
