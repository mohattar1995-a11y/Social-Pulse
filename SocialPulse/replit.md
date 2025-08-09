# Overview

The Crypto News Analyzer is a 24/7 automated cryptocurrency analysis system that monitors Reddit and Twitter for news about configurable cryptocurrencies, analyzes sentiment using Google Gemini AI, and delivers trading recommendations via Discord and Telegram notifications. The system is designed to work within free API limits while providing continuous autonomous operation with Arabic language support.

# User Preferences

Preferred communication style: Simple, everyday language.

# Recent Changes

- **2024-08-08**: Updated cryptocurrency list to focus on 14 specific coins: BTC, ETH, LINK, ADA, XRP, BNB, HBAR, ALGO, TRX, SOL, INJ, LTC, ICP, XLM
- **2024-08-08**: Successfully integrated Discord webhook notifications with rich embed formatting
- **2024-08-08**: Added Nitter scraper for Twitter data collection without API keys
- **2024-08-08**: Enhanced web interface with comprehensive testing capabilities for all data sources

# System Architecture

## Core Application Structure
- **Flask Web Application**: Provides a web dashboard for monitoring system status, managing cryptocurrency lists, and configuring API keys
- **Asynchronous Processing**: Main analysis loop runs in a separate thread to avoid blocking the web interface
- **Scheduled Operations**: News collection and analysis runs every 15 minutes using the schedule library

## Data Collection Layer
- **Multi-Source News Gathering**: Collects news from Reddit API (using PRAW) and Twitter via Nitter scraper (free alternative to Twitter API)
- **Nitter Integration**: Uses multiple Nitter instances to collect tweets without requiring Twitter API keys
- **Cryptocurrency List Management**: Reads from a configurable text file (`crypto_list.txt`) that can be updated weekly
- **Content Filtering**: Searches for mentions of tracked cryptocurrencies in post titles and content

## AI Analysis Engine
- **Google Gemini Integration**: Uses the latest google-genai SDK with Pydantic models for structured responses
- **Sentiment Analysis**: Determines positive/negative/neutral sentiment with confidence scores
- **Trading Recommendations**: Generates structured recommendations (Strong Buy, Buy, Hold, Sell, Strong Sell) with reasoning

## Data Persistence
- **SQLite Database**: Lightweight database with three main tables:
  - `processed_news`: Tracks processed content to prevent duplicates
  - `analysis_results`: Stores AI analysis results and recommendations
  - `system_logs`: Maintains operation logs and system events
- **Duplicate Prevention**: Uses unique constraints on news ID and source to avoid reprocessing

## Notification System
- **Multi-Channel Support**: Sends notifications to Discord webhooks and Telegram bots
- **Arabic Language Support**: Formats messages in Arabic with appropriate emojis and formatting
- **Configurable Thresholds**: Only sends notifications above minimum confidence levels

## Configuration Management
- **Environment-Based Config**: All API keys and settings loaded from environment variables
- **Validation System**: Checks for missing configuration and provides status feedback
- **Flexible Settings**: Configurable confidence thresholds and processing limits

## Web Interface
- **Real-Time Dashboard**: Shows system status, recent analyses, and performance statistics
- **Configuration Management**: Web forms for updating settings and cryptocurrency lists
- **RTL Support**: Arabic-friendly interface with proper right-to-left text direction

## Error Handling & Logging
- **Comprehensive Logging**: File and console logging with different severity levels
- **Graceful Degradation**: System continues operating even if some APIs are unavailable
- **Rate Limit Compliance**: Designed to work within free tier limits of all APIs

# External Dependencies

## AI Services
- **Google Gemini API**: Primary AI engine for sentiment analysis and trading recommendations
- **google-genai SDK**: Latest Python SDK for Gemini integration with Pydantic support

## Social Media APIs
- **Reddit API (PRAW)**: Collects news from cryptocurrency-related subreddits
- **Nitter Scraper**: Gathers tweets from Twitter using free Nitter proxy instances (no API keys required)

## Notification Services
- **Discord Webhooks**: Sends formatted trading recommendations to Discord channels
- **Telegram Bot API**: Delivers notifications to specified Telegram chats

## Web Framework & UI
- **Flask**: Lightweight web framework for the dashboard interface
- **Bootstrap 5**: Frontend CSS framework with RTL support for Arabic interface
- **Chart.js**: Data visualization for analysis statistics and trends

## Data Storage
- **SQLite**: Embedded database for tracking processed news and storing analysis results
- **File System**: Cryptocurrency list stored in plain text file for easy manual updates

## Python Libraries
- **asyncio**: Asynchronous programming for concurrent news collection
- **schedule**: Task scheduling for automated analysis cycles
- **pydantic**: Data validation and structured AI response parsing
- **requests**: HTTP client for API communications
- **logging**: Comprehensive system logging and monitoring