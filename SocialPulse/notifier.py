import asyncio
import logging
import requests
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class NotificationService:
    """Send notifications to Discord and Telegram"""
    
    def __init__(self, config):
        self.config = config
    
    async def send_recommendation(self, news_item: Dict[str, Any], analysis: Dict[str, Any]):
        """Send trading recommendation to all configured channels"""
        
        # Format the message
        message = self._format_message(news_item, analysis)
        
        # Send to Discord
        if self.config.discord_webhook_url:
            await self._send_discord_message(message)
        
        # Send to Telegram
        if self.config.telegram_bot_token and self.config.telegram_chat_id:
            await self._send_telegram_message(message)
    
    def _format_message(self, news_item: Dict[str, Any], analysis: Dict[str, Any]) -> str:
        """Format the recommendation message in Arabic"""
        
        # Emoji for recommendations
        recommendation_emojis = {
            'Strong Buy': '🚀📈',
            'Buy': '📈✅',
            'Hold': '⏸️💎',
            'Sell': '📉⚠️',
            'Strong Sell': '🔻❌'
        }
        
        # Sentiment emojis
        sentiment_emojis = {
            'positive': '😊',
            'negative': '😔',
            'neutral': '😐'
        }
        
        emoji = recommendation_emojis.get(analysis['recommendation'], '📊')
        sentiment_emoji = sentiment_emojis.get(analysis['sentiment'], '😐')
        
        message = f"""
🔍 **تحليل العملة الرقمية** {emoji}

💰 **العملة:** {analysis['crypto']}
📊 **التوصية:** {analysis['recommendation']}
{sentiment_emoji} **المشاعر:** {analysis['sentiment']}
🎯 **مستوى الثقة:** {analysis['confidence']:.2%}

📈 **احتمالية الشراء:** {analysis['buy_probability']:.2%}
📉 **احتمالية البيع:** {analysis['sell_probability']:.2%}

💡 **التفسير:**
{analysis['reasoning']}

📰 **مصدر الخبر:** {news_item['source'].upper()}
📝 **العنوان:** {news_item['title'][:100]}...
🔗 **الرابط:** {news_item['url']}

⏰ **وقت التحليل:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---
⚠️ هذا التحليل للأغراض التعليمية فقط وليس نصيحة مالية
        """.strip()
        
        return message
    
    def send_discord_notification(self, news_item: Dict[str, Any]) -> bool:
        """Send Discord notification (synchronous version for testing)"""
        try:
            if not self.config.discord_webhook_url:
                logger.warning("Discord webhook URL not configured")
                return False
            
            # Format message for Discord
            embed = {
                "title": f"🔍 {news_item.get('title', 'تحليل العملة الرقمية')}",
                "description": news_item.get('content', '')[:2000],  # Discord limit
                "color": self._get_color_from_analysis(news_item.get('analysis', {})),
                "fields": [
                    {
                        "name": "💰 العملة",
                        "value": news_item.get('crypto', 'غير محدد'),
                        "inline": True
                    },
                    {
                        "name": "📊 التوصية", 
                        "value": news_item.get('analysis', {}).get('recommendation', 'غير محدد'),
                        "inline": True
                    },
                    {
                        "name": "🎯 مستوى الثقة",
                        "value": f"{news_item.get('analysis', {}).get('confidence', 0):.1%}",
                        "inline": True
                    },
                    {
                        "name": "💡 السبب",
                        "value": news_item.get('analysis', {}).get('reasoning', 'لا يوجد تفسير')[:1000],
                        "inline": False
                    }
                ],
                "footer": {
                    "text": f"المصدر: {news_item.get('source', 'غير محدد').upper()} | وقت التحليل: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                },
                "timestamp": datetime.now().isoformat()
            }
            
            if news_item.get('url'):
                embed["url"] = news_item['url']
            
            payload = {
                "embeds": [embed],
                "username": "محلل العملات الرقمية",
                "avatar_url": "https://cdn-icons-png.flaticon.com/512/2722/2722012.png"
            }
            
            response = requests.post(
                self.config.discord_webhook_url,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 204:
                logger.info("Discord notification sent successfully")
                return True
            else:
                logger.error(f"Discord webhook failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending Discord notification: {e}")
            return False
    
    def _get_color_from_analysis(self, analysis: Dict[str, Any]) -> int:
        """Get Discord embed color based on recommendation"""
        colors = {
            'Strong Buy': 0x00FF00,  # Green
            'Buy': 0x90EE90,        # Light green  
            'Hold': 0xFFFF00,       # Yellow
            'Sell': 0xFF6347,       # Orange-red
            'Strong Sell': 0xFF0000, # Red
        }
        return colors.get(analysis.get('recommendation'), 0x808080)  # Gray default
    
    async def _send_discord_message(self, message: str):
        """Send message to Discord webhook"""
        try:
            payload = {
                "content": message,
                "username": "CryptoAnalyzer Bot",
                "avatar_url": "https://cdn-icons-png.flaticon.com/512/6001/6001527.png"
            }
            
            response = requests.post(self.config.discord_webhook_url, json=payload)
            
            if response.status_code == 204:
                logger.info("Message sent to Discord successfully")
            else:
                logger.error(f"Failed to send Discord message: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error sending Discord message: {e}")
    
    async def _send_telegram_message(self, message: str):
        """Send message to Telegram bot"""
        try:
            url = f"https://api.telegram.org/bot{self.config.telegram_bot_token}/sendMessage"
            
            payload = {
                "chat_id": self.config.telegram_chat_id,
                "text": message,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True
            }
            
            response = requests.post(url, json=payload)
            
            if response.status_code == 200:
                logger.info("Message sent to Telegram successfully")
            else:
                logger.error(f"Failed to send Telegram message: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"Error sending Telegram message: {e}")
    
    async def send_system_alert(self, message: str):
        """Send system alerts (errors, status updates)"""
        alert_message = f"🤖 **تنبيه النظام**\n\n{message}\n\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        if self.config.discord_webhook_url:
            await self._send_discord_message(alert_message)
        
        if self.config.telegram_bot_token and self.config.telegram_chat_id:
            await self._send_telegram_message(alert_message)