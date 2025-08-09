import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

class Database:
    """SQLite database for tracking processed news"""
    
    def __init__(self, db_path: str = "crypto_analyzer.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create processed_news table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS processed_news (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        news_id TEXT NOT NULL,
                        source TEXT NOT NULL,
                        crypto TEXT,
                        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(news_id, source)
                    )
                """)
                
                # Create analysis_results table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS analysis_results (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        news_id TEXT NOT NULL,
                        source TEXT NOT NULL,
                        crypto TEXT NOT NULL,
                        sentiment TEXT,
                        confidence REAL,
                        recommendation TEXT,
                        reasoning TEXT,
                        analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create system_logs table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS system_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        level TEXT NOT NULL,
                        message TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
    
    def is_news_processed(self, news_id: str, source: str) -> bool:
        """Check if news item has already been processed"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT 1 FROM processed_news WHERE news_id = ? AND source = ?",
                    (news_id, source)
                )
                result = cursor.fetchone()
                return result is not None
                
        except Exception as e:
            logger.error(f"Error checking processed news: {e}")
            return False
    
    def mark_news_processed(self, news_id: str, source: str, crypto: str = ""):
        """Mark news item as processed"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR IGNORE INTO processed_news (news_id, source, crypto) VALUES (?, ?, ?)",
                    (news_id, source, crypto)
                )
                conn.commit()
                
        except Exception as e:
            logger.error(f"Error marking news as processed: {e}")
    
    def save_analysis_result(self, news_id: str, source: str, crypto: str, 
                           sentiment: str, confidence: float, recommendation: str, reasoning: str):
        """Save analysis result to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO analysis_results 
                    (news_id, source, crypto, sentiment, confidence, recommendation, reasoning)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (news_id, source, crypto, sentiment, confidence, recommendation, reasoning))
                conn.commit()
                
        except Exception as e:
            logger.error(f"Error saving analysis result: {e}")
    
    def cleanup_old_records(self, days: int = 30):
        """Clean up old records to keep database size manageable"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Clean up old processed news
                cursor.execute(
                    "DELETE FROM processed_news WHERE processed_at < ?",
                    (cutoff_date,)
                )
                
                # Clean up old analysis results
                cursor.execute(
                    "DELETE FROM analysis_results WHERE analyzed_at < ?",
                    (cutoff_date,)
                )
                
                # Clean up old system logs
                cursor.execute(
                    "DELETE FROM system_logs WHERE created_at < ?",
                    (cutoff_date,)
                )
                
                conn.commit()
                logger.info(f"Cleaned up records older than {days} days")
                
        except Exception as e:
            logger.error(f"Error cleaning up old records: {e}")
    
    def get_statistics(self) -> dict:
        """Get database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Count total processed news
                cursor.execute("SELECT COUNT(*) FROM processed_news")
                total_processed = cursor.fetchone()[0]
                
                # Count analysis results
                cursor.execute("SELECT COUNT(*) FROM analysis_results")
                total_analyzed = cursor.fetchone()[0]
                
                # Count by recommendation
                cursor.execute("""
                    SELECT recommendation, COUNT(*) 
                    FROM analysis_results 
                    GROUP BY recommendation
                """)
                recommendations = dict(cursor.fetchall())
                
                return {
                    'total_processed': total_processed,
                    'total_analyzed': total_analyzed,
                    'recommendations': recommendations
                }
                
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {}
    
    def log_system_event(self, level: str, message: str):
        """Log system events to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO system_logs (level, message) VALUES (?, ?)",
                    (level, message)
                )
                conn.commit()
                
        except Exception as e:
            logger.error(f"Error logging system event: {e}")
