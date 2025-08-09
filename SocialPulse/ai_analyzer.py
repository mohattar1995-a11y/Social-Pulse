import json
import logging
import os
from typing import Dict, Any, Optional
from pydantic import BaseModel
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

class SentimentAnalysis(BaseModel):
    sentiment: str  # 'positive', 'negative', 'neutral'
    confidence: float  # 0.0 to 1.0
    buy_probability: float  # 0.0 to 1.0
    sell_probability: float  # 0.0 to 1.0
    recommendation: str  # 'Strong Buy', 'Buy', 'Hold', 'Sell', 'Strong Sell'
    reasoning: str  # Explanation of the analysis

class AIAnalyzer:
    """AI-powered news analysis using Google Gemini"""
    
    def __init__(self, config):
        self.config = config
        self.client = None
        self.setup_gemini()
    
    def setup_gemini(self):
        """Initialize Gemini AI client"""
        try:
            if self.config.gemini_api_key:
                self.client = genai.Client(api_key=self.config.gemini_api_key)
                logger.info("Gemini AI client initialized")
            else:
                logger.error("Gemini API key not provided")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini AI: {e}")
    
    async def analyze_news(self, news_item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze news item and generate trading recommendation"""
        
        if not self.client:
            logger.error("Gemini AI client not available")
            return None
        
        try:
            # Prepare text for analysis
            text_to_analyze = f"""
            العملة الرقمية: {news_item['crypto']}
            العنوان: {news_item['title']}
            المحتوى: {news_item['content']}
            المصدر: {news_item['source']}
            """
            
            # System prompt for analysis
            system_prompt = """
            أنت محلل خبير في العملات الرقمية. قم بتحليل النص المعطى وتحديد:
            1. المشاعر العامة (positive, negative, neutral)
            2. مستوى الثقة في التحليل (0.0 إلى 1.0)
            3. احتمالية موجة شراء (0.0 إلى 1.0)
            4. احتمالية موجة بيع (0.0 إلى 1.0)
            5. التوصية النهائية (Strong Buy, Buy, Hold, Sell, Strong Sell)
            6. تفسير مبسط للتحليل
            
            استجب بتنسيق JSON بالضبط كما هو محدد في النموذج.
            """
            
            response = self.client.models.generate_content(
                model="gemini-2.5-pro",
                contents=[
                    types.Content(role="user", parts=[types.Part(text=text_to_analyze)])
                ],
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=SentimentAnalysis,
                ),
            )
            
            if response.text:
                analysis_data = json.loads(response.text)
                analysis = SentimentAnalysis(**analysis_data)
                
                result = {
                    'sentiment': analysis.sentiment,
                    'confidence': analysis.confidence,
                    'buy_probability': analysis.buy_probability,
                    'sell_probability': analysis.sell_probability,
                    'recommendation': analysis.recommendation,
                    'reasoning': analysis.reasoning,
                    'crypto': news_item['crypto'],
                    'source': news_item['source']
                }
                
                logger.info(f"Analysis completed for {news_item['crypto']}: {analysis.recommendation}")
                return result
            
        except Exception as e:
            logger.error(f"Error analyzing news: {e}")
            
            # Fallback simple analysis
            try:
                return self.simple_sentiment_analysis(news_item)
            except Exception as fallback_error:
                logger.error(f"Fallback analysis also failed: {fallback_error}")
                return None
    
    def simple_sentiment_analysis(self, news_item: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback simple sentiment analysis"""
        try:
            text = f"{news_item['title']} {news_item['content']}".lower()
            
            # Simple keyword-based sentiment analysis
            positive_words = ['bullish', 'moon', 'pump', 'rally', 'surge', 'breakout', 'uptrend', 'growth', 'adoption', 'partnership']
            negative_words = ['bearish', 'dump', 'crash', 'drop', 'fall', 'decline', 'sell-off', 'correction', 'regulation', 'ban']
            
            positive_count = sum(1 for word in positive_words if word in text)
            negative_count = sum(1 for word in negative_words if word in text)
            
            if positive_count > negative_count:
                sentiment = 'positive'
                recommendation = 'Buy' if positive_count > 2 else 'Hold'
                confidence = min(0.8, (positive_count / (positive_count + negative_count + 1)))
            elif negative_count > positive_count:
                sentiment = 'negative'
                recommendation = 'Sell' if negative_count > 2 else 'Hold'
                confidence = min(0.8, (negative_count / (positive_count + negative_count + 1)))
            else:
                sentiment = 'neutral'
                recommendation = 'Hold'
                confidence = 0.5
            
            return {
                'sentiment': sentiment,
                'confidence': confidence,
                'buy_probability': 0.7 if sentiment == 'positive' else 0.3,
                'sell_probability': 0.7 if sentiment == 'negative' else 0.3,
                'recommendation': recommendation,
                'reasoning': f'تحليل مبسط بناءً على الكلمات المفتاحية: {positive_count} إيجابية، {negative_count} سلبية',
                'crypto': news_item['crypto'],
                'source': news_item['source']
            }
            
        except Exception as e:
            logger.error(f"Simple analysis failed: {e}")
            return None
