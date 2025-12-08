"""
Main Detection Pipeline Script
Orchestrates the complete disease detection workflow

Usage:
    python scripts/run_detection.py [options]

Options:
    --skip-decay      Skip the time decay step
    --skip-fetch      Skip fetching new articles (use cached)
    --max-articles N  Maximum articles to process per feed
    --dry-run         Don't save to database, just show what would be done
    --verbose         Show detailed output
"""

import os
import sys
import argparse
import logging
from datetime import datetime
from typing import List, Dict, Optional
from uuid import UUID
import json

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import LOG_LEVEL, LOG_FILE, ICD11_CSV_PATH
from models.schemas import Article, ExtractionResult, DiseaseSignal
from models.database import get_db_client
from engines.feed_fetcher import FeedFetcher
from engines.extraction import ExtractionEngine
from engines.normalization import NormalizationEngine
from engines.scoring import ScoringEngine
from engines.credibility import CredibilityEngine
from engines.bayesian import BayesianEngine
from engines.clustering import ClusteringEngine


# Set up logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, mode='a')
    ]
)
logger = logging.getLogger(__name__)


class DetectionPipeline:
    """
    Main pipeline for disease detection from news feeds
    """
    
    def __init__(self, dry_run: bool = False, verbose: bool = False):
        """
        Initialize the detection pipeline
        
        Args:
            dry_run: If True, don't save to database
            verbose: If True, show detailed output
        """
        self.dry_run = dry_run
        self.verbose = verbose
        
        # Initialize engines
        self.feed_fetcher = FeedFetcher()
        self.extraction_engine = None
        self.normalization_engine = NormalizationEngine()
        
        # 5-Layer scoring engines
        self.scoring_engine = ScoringEngine()
        self.credibility_engine = CredibilityEngine()
        self.bayesian_engine = BayesianEngine()
        self.clustering_engine = ClusteringEngine()
        
        # Database client (lazy init)
        self._db = None
        
        # Statistics
        self.stats = {
            "articles_fetched": 0,
            "articles_processed": 0,
            "articles_skipped": 0,
            "signals_extracted": 0,
            "signals_matched": 0,
            "signals_unmatched": 0,
            "diseases_updated": 0,
            "decay_applied": 0,
            "errors": 0
        }
    
    @property
    def db(self):
        """Lazy-loaded database client"""
        if self._db is None:
            self._db = get_db_client()
        return self._db
    
    def _init_extraction_engine(self):
        """Initialize extraction engine (requires API key)"""
        if self.extraction_engine is None:
            self.extraction_engine = ExtractionEngine()
    
    def _init_normalization_engine(self):
        """Initialize normalization engine with disease data"""
        if not self.normalization_engine.disease_data:
            # Try CSV first (faster)
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            csv_path = os.path.join(base_dir, ICD11_CSV_PATH)
            
            if os.path.exists(csv_path):
                self.normalization_engine.load_diseases_from_csv(csv_path)
            else:
                self.normalization_engine.load_diseases_from_database()
    
    # ========================================================================
    # Step 1: Apply Time Decay
    # ========================================================================
    
    def apply_time_decay(self) -> Dict:
        """
        Apply time decay to all diseases with risk scores
        
        Returns:
            Summary of decay application
        """
        logger.info("Applying time decay to disease scores...")
        
        if self.dry_run:
            logger.info("  [DRY RUN] Skipping actual decay updates")
            return {"dry_run": True}
        
        summary = self.scoring_engine.apply_decay_to_all_diseases()
        
        self.stats["decay_applied"] = summary.get("decayed", 0) + summary.get("zeroed", 0)
        
        logger.info(f"  Decay applied: {summary}")
        return summary
    
    # ========================================================================
    # Step 2: Fetch Articles
    # ========================================================================
    
    def fetch_articles(self, max_per_feed: int = 20) -> List[Article]:
        """
        Fetch articles from all RSS feeds
        
        Args:
            max_per_feed: Maximum articles per feed
            
        Returns:
            List of Article objects
        """
        logger.info("Fetching articles from RSS feeds...")
        
        articles = self.feed_fetcher.fetch_all_feeds(max_articles_per_feed=max_per_feed)
        self.stats["articles_fetched"] = len(articles)
        
        logger.info(f"  Fetched {len(articles)} articles")
        return articles
    
    # ========================================================================
    # Step 3: Filter Processed Articles
    # ========================================================================
    
    def filter_processed(self, articles: List[Article]) -> List[Article]:
        """
        Filter out articles that have already been processed
        
        Args:
            articles: List of articles to filter
            
        Returns:
            List of unprocessed articles
        """
        logger.info("Filtering already processed articles...")
        
        if self.dry_run:
            # In dry run, don't filter
            return articles
        
        new_articles = []
        for article in articles:
            if not self.db.check_article_processed(article.url):
                new_articles.append(article)
            else:
                self.stats["articles_skipped"] += 1
        
        logger.info(f"  New articles: {len(new_articles)}, Skipped: {self.stats['articles_skipped']}")
        return new_articles
    
    # ========================================================================
    # Step 4: Process Articles
    # ========================================================================
    
    def process_article(self, article: Article) -> List[Dict]:
        """
        Process a single article through extraction, normalization, and scoring
        
        Args:
            article: Article to process
            
        Returns:
            List of processed signals with results
        """
        results = []
        
        if self.verbose:
            logger.info(f"    Processing: {article.title[:60]}...")
        
        try:
            # Extract signals using Gemini
            self._init_extraction_engine()
            extraction = self.extraction_engine.extract_signals(article)
            
            if not extraction.is_health_related:
                if self.verbose:
                    logger.info(f"      Not health related (confidence: {extraction.confidence})")
                return results
            
            if self.verbose:
                logger.info(f"      Found {len(extraction.signals)} signals")
            
            # Process each signal
            for signal in extraction.signals:
                result = self.process_signal(article, signal, extraction.confidence)
                if result:
                    results.append(result)
                    self.stats["signals_extracted"] += 1
        
        except Exception as e:
            logger.error(f"    Error processing article: {str(e)}")
            self.stats["errors"] += 1
        
        return results
    
    def process_signal(
        self,
        article: Article,
        signal: DiseaseSignal,
        confidence: float
    ) -> Optional[Dict]:
        """
        Process a single disease signal
        
        Args:
            article: Source article
            signal: Extracted disease signal
            confidence: Extraction confidence score
            
        Returns:
            Processing result dictionary or None
        """
        self._init_normalization_engine()
        
        # Normalize disease
        disease, locations = self.normalization_engine.normalize_signal(signal)
        
        if not disease:
            if self.verbose:
                logger.info(f"      Could not match disease: {signal.disease_name}")
            self.stats["signals_unmatched"] += 1
            self._log_unmatched_disease(signal.disease_name)
            return None
        
        self.stats["signals_matched"] += 1
        
        if self.verbose:
            logger.info(f"      Matched: {signal.disease_name} -> {disease.get('icd_code')} - {disease.get('title')[:40]}")
        
        # === 5-LAYER SCORING APPROACH ===
        
        # Get location info
        location_name = locations[0]['name'] if locations else ""
        
        # LAYER 1: Calculate Credibility
        signal_data = {
            "location_name": location_name,
            "case_count": signal.case_count,
            "death_count": signal.death_count,
            "time_reference": signal.time_reference
        }
        
        credibility_result = self.credibility_engine.calculate_credibility(
            source_name=article.source_name,
            source_credibility=article.source_credibility,
            signal_data=signal_data,
            corroboration_count=1  # TODO: Query database for actual count
        )
        
        # LAYER 2: Calculate Outbreak Probability (Bayesian)
        bayesian_result = self.bayesian_engine.calculate_outbreak_probability(
            disease_metadata=disease,
            signal_data={
                "case_count": signal.case_count,
                "death_count": signal.death_count,
                "severity": signal.severity,
                "status": signal.status,
                "credibility_score": credibility_result["final_credibility"]
            },
            location=location_name,
            current_date=datetime.now()
        )
        
        # LAYER 3: Calculate MCDA Final Score
        disease_severity = self.scoring_engine.calculate_disease_severity_score(disease)
        population_impact = self.scoring_engine.calculate_population_impact_score(
            location=location_name,
            case_count=signal.case_count
        )
        
        mcda_result = self.scoring_engine.calculate_final_risk_score(
            outbreak_probability=bayesian_result["outbreak_probability"],
            disease_severity=disease_severity,
            population_impact=population_impact,
            signal_quality=credibility_result["final_credibility"],
            spatial_cluster_bonus=0.0  # Clustering done separately
        )
        
        new_score = mcda_result["final_score"]
        classification = self.scoring_engine.classify_score(new_score)
        current_score = disease.get('risk_score', 0.0)
        
        if self.verbose:
            logger.info(f"      MCDA Score: {current_score:.4f} -> {new_score:.4f} ({classification})")
            logger.info(f"      Breakdown: Outbreak={bayesian_result['outbreak_probability']:.3f}, "
                       f"Severity={disease_severity:.3f}, Impact={population_impact:.3f}, "
                       f"Quality={credibility_result['final_credibility']:.3f}")
        
        # Prepare result with complete breakdown
        result = {
            "article_url": article.url,
            "article_title": article.title,
            "source_name": article.source_name,
            "source_credibility": article.source_credibility,
            "disease_id": disease.get('id'),
            "disease_icd_code": disease.get('icd_code'),
            "disease_title": disease.get('title'),
            "signal": {
                "disease_name": signal.disease_name,
                "severity": signal.severity,
                "status": signal.status,
                "case_count": signal.case_count,
                "death_count": signal.death_count
            },
            "locations": locations,
            "old_score": current_score,
            "new_score": new_score,
            "classification": classification,
            "scoring_breakdown": {
                "credibility": credibility_result["final_credibility"],
                "outbreak_probability": bayesian_result["outbreak_probability"],
                "disease_severity": disease_severity,
                "population_impact": population_impact,
                "mcda_final": new_score
            }
        }
        
        # Save to database (if not dry run)
        if not self.dry_run:
            self._save_signal(article, signal, disease, locations, new_score, confidence)
            self.stats["diseases_updated"] += 1
        
        return result
    
    def _save_signal(
        self,
        article: Article,
        signal: DiseaseSignal,
        disease: Dict,
        locations: List[Dict],
        new_score: float,
        confidence: float
    ):
        """Save signal to database and update disease score"""
        try:
            # Get the actual disease from Supabase by ICD code (not from CSV!)
            icd_code = disease.get('icd_code')
            if not icd_code or str(icd_code).lower() in ['nan', 'none', '']:
                # Try by title if no ICD code
                title_clean = disease.get('title_clean', '')
                if not title_clean:
                    logger.error(f"      Cannot save: disease has no ICD code or clean title")
                    return
                
                # Look up by title_clean
                db_disease = self.db.client.table("diseases").select("*").eq("title_clean", title_clean).limit(1).execute()
                if not db_disease.data:
                    logger.error(f"      Cannot save: disease '{title_clean}' not found in Supabase")
                    return
                disease_from_db = db_disease.data[0]
            else:
                # Look up by ICD code
                db_disease = self.db.client.table("diseases").select("*").eq("icd_code", icd_code).limit(1).execute()
                if not db_disease.data:
                    logger.error(f"      Cannot save: disease with ICD '{icd_code}' not found in Supabase")
                    return
                disease_from_db = db_disease.data[0]
            
            disease_id_str = disease_from_db['id']
            
            # Get primary location
            primary_location = locations[0] if locations else {}
            
            # Create signal record
            signal_data = {
                "article_url": article.url,
                "article_title": article.title,
                "source_name": article.source_name,
                "source_credibility": article.source_credibility,
                "published_at": article.published_at.isoformat() if article.published_at else None,
                "disease_id": disease_id_str,  # Use the UUID from Supabase
                "location_name": primary_location.get('name'),
                "latitude": primary_location.get('latitude'),
                "longitude": primary_location.get('longitude'),
                "severity": signal.severity,
                "case_count": signal.case_count,
                "death_count": signal.death_count,
                "raw_extraction": {
                    "disease_name": signal.disease_name,
                    "aliases": signal.disease_aliases,
                    "status": signal.status,
                    "time_reference": signal.time_reference,
                    "key_phrases": signal.key_phrases,
                    "confidence": confidence
                }
            }
            
            # Insert signal
            saved_signal = self.db.insert_news_signal(signal_data)
            signal_id = UUID(saved_signal['id']) if saved_signal else None
            
            # Update disease score
            disease_id = UUID(disease_id_str)
            self.scoring_engine.update_disease_score(
                disease_id,
                new_score,
                signal_id=signal_id,
                reason="signal_detected"
            )
            
        except Exception as e:
            logger.error(f"      Error saving signal: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            self.stats["errors"] += 1
    
    def _log_unmatched_disease(self, disease_name: str):
        """Log unmatched disease names for later review"""
        log_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "unmatched_diseases.log"
        )
        try:
            with open(log_file, 'a') as f:
                f.write(f"{datetime.now().isoformat()} - {disease_name}\n")
        except:
            pass
    
    # ========================================================================
    # Main Pipeline
    # ========================================================================
    
    def run(
        self,
        skip_decay: bool = False,
        skip_fetch: bool = False,
        max_articles_per_feed: int = 20,
        cached_articles: List[Article] = None
    ) -> Dict:
        """
        Run the complete detection pipeline
        
        Args:
            skip_decay: Skip time decay step
            skip_fetch: Skip article fetching
            max_articles_per_feed: Max articles per RSS feed
            cached_articles: Pre-fetched articles (if skip_fetch)
            
        Returns:
            Pipeline execution summary
        """
        start_time = datetime.now()
        
        logger.info("=" * 60)
        logger.info("Disease Detection Pipeline (5-Layer Risk Assessment)")
        logger.info("=" * 60)
        logger.info(f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        if self.dry_run:
            logger.info("[DRY RUN MODE - No database changes will be made]")
        logger.info("")
        logger.info("Engines: Extraction + Normalization + 5-Layer Scoring")
        logger.info("  Layer 1: Credibility (RELIANCE)")
        logger.info("  Layer 2: Bayesian Risk Assessment")
        logger.info("  Layer 3: MCDA/AHP Final Scoring")
        logger.info("  Layer 4: Phase-Aware Time Decay")
        logger.info("  Layer 5: Spatial Clustering (DBSCAN)")
        logger.info("")
        
        try:
            # Step 1: Apply time decay
            if not skip_decay:
                self.apply_time_decay()
            else:
                logger.info("Skipping time decay (--skip-decay)")
            
            logger.info("")
            
            # Step 2: Fetch articles
            if skip_fetch and cached_articles:
                articles = cached_articles
                self.stats["articles_fetched"] = len(articles)
                logger.info(f"Using {len(articles)} cached articles (--skip-fetch)")
            else:
                articles = self.fetch_articles(max_per_feed=max_articles_per_feed)
            
            logger.info("")
            
            # Step 3: Filter processed articles
            articles = self.filter_processed(articles)
            
            logger.info("")
            
            # Step 4: Process articles
            logger.info(f"Processing {len(articles)} articles...")
            
            all_results = []
            for i, article in enumerate(articles, 1):
                logger.info(f"  [{i}/{len(articles)}] {article.source_name}")
                results = self.process_article(article)
                all_results.extend(results)
                self.stats["articles_processed"] += 1
            
            # Summary
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            logger.info("")
            logger.info("=" * 60)
            logger.info("Pipeline Summary")
            logger.info("=" * 60)
            logger.info(f"Duration: {duration:.1f} seconds")
            logger.info(f"Articles fetched: {self.stats['articles_fetched']}")
            logger.info(f"Articles processed: {self.stats['articles_processed']}")
            logger.info(f"Articles skipped: {self.stats['articles_skipped']}")
            logger.info(f"Signals extracted: {self.stats['signals_extracted']}")
            logger.info(f"Signals matched: {self.stats['signals_matched']}")
            logger.info(f"Signals unmatched: {self.stats['signals_unmatched']}")
            logger.info(f"Diseases updated: {self.stats['diseases_updated']}")
            logger.info(f"Decay applied: {self.stats['decay_applied']}")
            logger.info(f"Errors: {self.stats['errors']}")
            logger.info("=" * 60)
            
            return {
                "success": True,
                "duration_seconds": duration,
                "stats": self.stats,
                "results": all_results
            }
            
        except Exception as e:
            logger.error(f"Pipeline error: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e),
                "stats": self.stats
            }


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Run the disease detection pipeline')
    parser.add_argument('--skip-decay', action='store_true', help='Skip time decay step')
    parser.add_argument('--skip-fetch', action='store_true', help='Skip fetching articles')
    parser.add_argument('--max-articles', type=int, default=10, help='Max articles per feed')
    parser.add_argument('--dry-run', action='store_true', help='Don\'t save to database')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    args = parser.parse_args()
    
    # Run pipeline
    pipeline = DetectionPipeline(dry_run=args.dry_run, verbose=args.verbose)
    
    result = pipeline.run(
        skip_decay=args.skip_decay,
        skip_fetch=args.skip_fetch,
        max_articles_per_feed=args.max_articles
    )
    
    # Print high-risk diseases (if any matched)
    if result.get('results'):
        print("\n" + "=" * 60)
        print("Signals Detected:")
        print("=" * 60)
        for r in result['results']:
            print(f"\n  Disease: {r['disease_title'][:50]}")
            print(f"  ICD Code: {r['disease_icd_code']}")
            print(f"  Source: {r['source_name']}")
            print(f"  Severity: {r['signal']['severity']}")
            print(f"  Score: {r['old_score']:.4f} -> {r['new_score']:.4f} ({r['classification']})")
    
    sys.exit(0 if result.get('success') else 1)


if __name__ == "__main__":
    main()
