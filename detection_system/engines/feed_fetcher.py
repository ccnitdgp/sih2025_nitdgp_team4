"""
Feed Fetcher Engine
Collects articles from healthcare RSS feeds

This engine fetches news articles from various healthcare RSS sources
and returns them in a standardized format for further processing.
"""

import os
import sys
from typing import List, Optional
from datetime import datetime
import time

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import feedparser
from dateutil import parser as date_parser

from models.schemas import Article
from rssfeeds import HEALTHCARE_RSS_FEEDS


class FeedFetcher:
    """
    Fetches and parses RSS feeds from healthcare sources
    """
    
    def __init__(self, feeds: List[dict] = None):
        """
        Initialize the feed fetcher
        
        Args:
            feeds: List of feed configurations. Uses HEALTHCARE_RSS_FEEDS by default.
        """
        self.feeds = feeds or HEALTHCARE_RSS_FEEDS
        self.fetch_delay = 0.5  # Delay between fetches to avoid overwhelming servers
    
    def fetch_feed(self, feed_config: dict) -> List[Article]:
        """
        Fetch articles from a single RSS feed
        
        Args:
            feed_config: Feed configuration dictionary with url, source, region, etc.
            
        Returns:
            List of Article objects from the feed
        """
        url = feed_config['url']
        source_name = feed_config['source']
        credibility = feed_config.get('credibility', 80)
        
        articles = []
        
        try:
            feed = feedparser.parse(url)
            
            if feed.bozo:
                print(f"  Warning: Parse error for {source_name}: {feed.bozo_exception}")
                return articles
            
            for entry in feed.entries:
                article = self._parse_entry(entry, source_name, credibility)
                if article:
                    articles.append(article)
                    
        except Exception as e:
            print(f"  Error fetching {source_name}: {str(e)}")
        
        return articles
    
    def _parse_entry(self, entry: dict, source_name: str, credibility: int) -> Optional[Article]:
        """
        Parse a single feed entry into an Article object
        
        Args:
            entry: feedparser entry dictionary
            source_name: Name of the RSS source
            credibility: Credibility score of the source
            
        Returns:
            Article object or None if parsing fails
        """
        try:
            # Get URL (try multiple fields)
            url = entry.get('link') or entry.get('id') or entry.get('guid')
            if not url:
                return None
            
            # Get title
            title = entry.get('title', '')
            if not title:
                return None
            
            # Get summary/description
            summary = entry.get('summary') or entry.get('description') or ''
            # Clean up HTML from summary
            if summary:
                # Simple HTML tag removal
                import re
                summary = re.sub(r'<[^>]+>', '', summary)
                summary = summary[:1000]  # Limit length
            
            # Parse published date
            published_at = None
            date_str = entry.get('published') or entry.get('updated') or entry.get('pubDate')
            if date_str:
                try:
                    published_at = date_parser.parse(date_str)
                except:
                    pass
            
            return Article(
                url=url,
                title=title,
                summary=summary,
                published_at=published_at,
                source_name=source_name,
                source_credibility=credibility
            )
            
        except Exception as e:
            print(f"    Error parsing entry: {str(e)}")
            return None
    
    def fetch_all_feeds(self, max_articles_per_feed: int = 50) -> List[Article]:
        """
        Fetch articles from all configured RSS feeds
        
        Args:
            max_articles_per_feed: Maximum articles to collect per feed
            
        Returns:
            List of all Article objects from all feeds
        """
        all_articles = []
        total_feeds = len(self.feeds)
        
        print(f"Fetching from {total_feeds} RSS feeds...")
        
        for i, feed_config in enumerate(self.feeds, 1):
            source_name = feed_config['source']
            print(f"  [{i}/{total_feeds}] {source_name}...", end=" ")
            
            articles = self.fetch_feed(feed_config)
            
            # Limit articles per feed
            articles = articles[:max_articles_per_feed]
            
            all_articles.extend(articles)
            print(f"{len(articles)} articles")
            
            # Delay between fetches
            if i < total_feeds:
                time.sleep(self.fetch_delay)
        
        print(f"Total articles collected: {len(all_articles)}")
        return all_articles
    
    def fetch_recent_articles(self, hours: int = 24, max_articles_per_feed: int = 20) -> List[Article]:
        """
        Fetch only recent articles (within specified hours)
        
        Args:
            hours: Number of hours to look back
            max_articles_per_feed: Maximum articles per feed
            
        Returns:
            List of recent Article objects
        """
        cutoff = datetime.now().timestamp() - (hours * 3600)
        all_articles = self.fetch_all_feeds(max_articles_per_feed)
        
        recent_articles = []
        for article in all_articles:
            if article.published_at:
                if article.published_at.timestamp() >= cutoff:
                    recent_articles.append(article)
            else:
                # Include articles without date (might be recent)
                recent_articles.append(article)
        
        return recent_articles


def get_feed_fetcher() -> FeedFetcher:
    """Get a FeedFetcher instance"""
    return FeedFetcher()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Feed Fetcher Test")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    fetcher = FeedFetcher()
    articles = fetcher.fetch_all_feeds(max_articles_per_feed=5)
    
    print()
    print("Sample articles:")
    print("-" * 60)
    
    for i, article in enumerate(articles[:10], 1):
        print(f"\n{i}. [{article.source_name}] {article.title[:80]}...")
        if article.published_at:
            print(f"   Published: {article.published_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"   URL: {article.url[:60]}...")
    
    print()
    print("=" * 60)
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
