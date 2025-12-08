"""
RSS Feed Tester
Tests healthcare RSS feeds for accessibility and validity
"""

import feedparser
import time
from datetime import datetime
from healthcare_datasources import HEALTHCARE_RSS_FEEDS


def test_rss_feed(feed_info):
    """Test a single RSS feed"""
    url = feed_info['url']
    source = feed_info['source']
    
    try:
        print(f"\n{'='*80}")
        print(f"Testing: {source}")
        print(f"URL: {url}")
        print(f"Region: {feed_info['region']} | Language: {feed_info['language']} | Credibility: {feed_info['credibility']}")
        print('-'*80)
        
        # Parse the feed
        feed = feedparser.parse(url)
        
        # Check for parsing errors
        if feed.bozo:
            print(f"❌ FAILED - Parse Error: {feed.bozo_exception}")
            return False
        
        # Check if feed has entries
        if not feed.entries:
            print(f"⚠️  WARNING - Feed parsed but no entries found")
            return False
        
        # Display feed information
        feed_title = feed.feed.get('title', 'N/A')
        feed_desc = feed.feed.get('description', 'N/A')
        entries_count = len(feed.entries)
        
        print(f"✅ SUCCESS")
        print(f"Feed Title: {feed_title}")
        print(f"Feed Description: {feed_desc[:100]}..." if len(feed_desc) > 100 else f"Feed Description: {feed_desc}")
        print(f"Total Entries: {entries_count}")
        
        # Display latest 3 entries
        if entries_count > 0:
            print(f"\nLatest {min(3, entries_count)} entries:")
            for i, entry in enumerate(feed.entries[:3], 1):
                title = entry.get('title', 'No title')
                published = entry.get('published', 'No date')
                print(f"  {i}. {title}")
                print(f"     Published: {published}")
        
        return True
        
    except Exception as e:
        print(f"❌ FAILED - Exception: {str(e)}")
        return False


def main():
    """Main test function"""
    print("="*80)
    print("HEALTHCARE RSS FEEDS TESTER")
    print("="*80)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total feeds to test: {len(HEALTHCARE_RSS_FEEDS)}")
    
    results = {
        'total': len(HEALTHCARE_RSS_FEEDS),
        'success': 0,
        'failed': 0,
        'failed_feeds': []
    }
    
    # Test each feed
    for i, feed_info in enumerate(HEALTHCARE_RSS_FEEDS, 1):
        print(f"\n[{i}/{results['total']}]", end=" ")
        
        success = test_rss_feed(feed_info)
        
        if success:
            results['success'] += 1
        else:
            results['failed'] += 1
            results['failed_feeds'].append({
                'source': feed_info['source'],
                'url': feed_info['url']
            })
        
        # Small delay to avoid overwhelming servers
        time.sleep(0.5)
    
    # Print summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Total Feeds Tested: {results['total']}")
    print(f"✅ Successful: {results['success']} ({results['success']/results['total']*100:.1f}%)")
    print(f"❌ Failed: {results['failed']} ({results['failed']/results['total']*100:.1f}%)")
    
    if results['failed_feeds']:
        print("\nFailed Feeds:")
        for feed in results['failed_feeds']:
            print(f"  - {feed['source']}")
            print(f"    URL: {feed['url']}")
    
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)


if __name__ == "__main__":
    main()

