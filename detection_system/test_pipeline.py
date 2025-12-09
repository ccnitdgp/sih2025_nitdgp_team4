"""
Comprehensive test script for ALL 5 layers of the disease detection pipeline
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engines.extraction import ExtractionEngine
from engines.normalization import NormalizationEngine
from engines.credibility import CredibilityEngine
from engines.bayesian import BayesianEngine
from engines.scoring import ScoringEngine
from engines.clustering import ClusteringEngine


def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_section(title):
    """Print a section header"""
    print(f"\n{title}")
    print("-" * 70)


def test_pipeline():
    """Test the complete 5-layer disease detection pipeline"""
    
    print_header("AROGYAM - Testing Complete 5-Layer Risk Assessment Pipeline")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Sample test cases (both news articles and symptom descriptions)
    test_articles = [
        {
            "title": "WHO reports cholera outbreak in Nigeria",
            "text": "The World Health Organization has confirmed 250 new cholera cases in Lagos, Nigeria over the past two weeks. At least 15 deaths have been reported. Emergency medical teams have been deployed to affected areas.",
            "source_credibility": 98
        },
        {
            "title": "Patient symptoms - Maharashtra visit",
            "text": "Patient visited Maharashtra 3 days ago for a wedding. Since then experiencing high fever (103°F), severe stomach ache, vomiting, and diarrhea. Also complaining of headache and body aches.",
            "source_credibility": 80
        },
        {
            "title": "Dengue fever cases surge in Southeast Asia",
            "text": "Thailand and Vietnam are experiencing a significant increase in dengue fever cases as the rainy season continues. Over 10,000 cases have been reported in Thailand alone, with Bangkok being the most affected city.",
            "source_credibility": 95
        }
    ]
    
    # Initialize all engines
    print_section("Initializing ALL Engines (5 Layers)")
    
    print("Loading Extraction Engine...")
    extraction_engine = ExtractionEngine()
    print("✓ Extraction Engine loaded")
    
    print("\nLoading Normalization Engine...")
    normalization_engine = NormalizationEngine()
    csv_path = os.path.join(os.path.dirname(__file__), "data", "icd11_diseases.csv")
    if os.path.exists(csv_path):
        normalization_engine.load_diseases_from_csv(csv_path)
        print("✓ Normalization Engine loaded with disease database")
    else:
        print("⚠ Warning: Disease CSV not found - normalization will be limited")
    
    print("\nInitializing Layer 1: Credibility Engine...")
    credibility_engine = CredibilityEngine()
    print("✓ Layer 1: Credibility Engine (RELIANCE method)")
    
    print("\nInitializing Layer 2: Bayesian Engine...")
    bayesian_engine = BayesianEngine()
    print("✓ Layer 2: Bayesian Risk Assessment")
    
    print("\nInitializing Layer 3: MCDA/AHP Scoring Engine...")
    scoring_engine = ScoringEngine()
    print("✓ Layer 3: Multi-Criteria Decision Analysis")
    
    print("\nInitializing Layer 5: Spatial Clustering Engine...")
    clustering_engine = ClusteringEngine()
    print("✓ Layer 5: DBSCAN Spatial Clustering")
    
    print("\n✓ All engines initialized successfully!")
    
    # Process each article through ALL 5 layers
    all_test_signals = []  # Collect for clustering test
    
    for i, article in enumerate(test_articles, 1):
        print_header(f"TEST {i}: {article['title']}")
        
        # STEP 1: Extraction
        print_section("Step 1: Extraction")
        print(f"Input Text: {article['text'][:100]}...")
        
        extraction_result = extraction_engine.extract_from_text(
            title=article['title'],
            content=article['text'],
            source="Test"
        )
        
        print(f"\n✓ Extraction Complete")
        print(f"  Health Related: {extraction_result.is_health_related}")
        print(f"  Confidence: {extraction_result.confidence:.2%}")
        print(f"  Signals Found: {len(extraction_result.signals)}")
        
        # Process each signal through remaining layers
        if extraction_result.signals:
            for j, signal in enumerate(extraction_result.signals, 1):
                print_section(f"Signal {j}: {signal.disease_name}")
                
                # STEP 2: Normalization
                print("STEP 2: Normalization")
                print("  Raw Info:")
                print(f"    Severity: {signal.severity}")
                print(f"    Status: {signal.status}")
                print(f"    Cases: {signal.case_count or 'N/A'}")
                print(f"    Deaths: {signal.death_count or 'N/A'}")
                
                disease_match = normalization_engine.normalize_disease(
                    signal.disease_name,
                    signal.disease_aliases
                )
                
                if disease_match:
                    icd_code = disease_match.get("icd_code")
                    icd_title = disease_match.get("title")
                    print(f"\n  ✓ ICD-11 Match:")
                    print(f"    Code: {icd_code}")
                    print(f"    Title: {icd_title}")
                else:
                    print(f"\n  ✗ No ICD-11 match found")
                
                # Normalize locations
                locations = []
                if signal.locations:
                    print(f"\n  Locations:")
                    for loc in signal.locations:
                        loc_result = normalization_engine.normalize_location(loc)
                        locations.append(loc_result)
                        print(f"    📍 {loc_result['name']}, {loc_result['country']}")
                        if loc_result['latitude']:
                            print(f"       Coordinates: ({loc_result['latitude']:.4f}, {loc_result['longitude']:.4f})")
                
                # STEP 3: Layer 1 - Credibility Scoring
                print("\n  LAYER 1: Credibility Scoring (RELIANCE)")
                signal_data = {
                    "location_name": locations[0]['name'] if locations else "",
                    "case_count": signal.case_count,
                    "death_count": signal.death_count,
                    "time_reference": signal.time_reference
                }
                
                credibility_result = credibility_engine.calculate_credibility(
                    source_name="Test Source",
                    source_credibility=article['source_credibility'],
                    signal_data=signal_data,
                    corroboration_count=1
                )
                
                print(f"    Final Credibility: {credibility_result['final_credibility']:.4f}")
                print(f"    Breakdown: Authority={credibility_result['breakdown']['source_authority']:.3f}, "
                      f"Corroboration={credibility_result['breakdown']['corroboration']:.3f}, "
                      f"Completeness={credibility_result['breakdown']['completeness']:.3f}")
                
                # STEP 4: Layer 2 - Bayesian Risk Assessment
                print("\n  LAYER 2: Bayesian Risk Assessment")
                disease_metadata = disease_match or {}
                signal_data_bayesian = {
                    "case_count": signal.case_count,
                    "death_count": signal.death_count,
                    "severity": signal.severity,
                    "status": signal.status,
                    "credibility_score": credibility_result['final_credibility']
                }
                
                bayesian_result = bayesian_engine.calculate_outbreak_probability(
                    disease_metadata=disease_metadata,
                    signal_data=signal_data_bayesian,
                    location=locations[0]['name'] if locations else "",
                    current_date=datetime.now()
                )
                
                print(f"    Outbreak Probability: {bayesian_result['outbreak_probability']:.4f} ({bayesian_result['outbreak_probability']*100:.1f}%)")
                print(f"    Prior: {bayesian_result['breakdown']['prior']:.4f}, Likelihood: {bayesian_result['breakdown']['likelihood']:.4f}")
                
                # STEP 5: Layer 3 - MCDA/AHP Scoring
                print("\n  LAYER 3: MCDA/AHP Final Risk Scoring")
                
                disease_severity = scoring_engine.calculate_disease_severity_score(disease_metadata)
                population_impact = scoring_engine.calculate_population_impact_score(
                    location=locations[0]['name'] if locations else "",
                    case_count=signal.case_count
                )
                
                mcda_result = scoring_engine.calculate_final_risk_score(
                    outbreak_probability=bayesian_result['outbreak_probability'],
                    disease_severity=disease_severity,
                    population_impact=population_impact,
                    signal_quality=credibility_result['final_credibility'],
                    spatial_cluster_bonus=0.0
                )
                
                print(f"    Final Risk Score: {mcda_result['final_score']:.4f}")
                print(f"    Classification: {scoring_engine.classify_score(mcda_result['final_score'])}")
                print(f"    MCDA Breakdown:")
                print(f"      - Outbreak Prob (40%): {mcda_result['breakdown']['outbreak_probability']:.4f}")
                print(f"      - Disease Severity (30%): {mcda_result['breakdown']['disease_severity']:.4f}")
                print(f"      - Population Impact (20%): {mcda_result['breakdown']['population_impact']:.4f}")
                print(f"      - Signal Quality (10%): {mcda_result['breakdown']['signal_quality']:.4f}")
                
                # Collect for clustering test
                if locations and locations[0]['latitude']:
                    all_test_signals.append({
                        "latitude": locations[0]['latitude'],
                        "longitude": locations[0]['longitude'],
                        "disease_name": signal.disease_name
                    })
                
                if signal.key_phrases:
                    print(f"\n  Key Phrases: {', '.join(signal.key_phrases)}")
        else:
            print("\nNo disease signals extracted from this article")
    
    # STEP 6: Layer 5 - Spatial Clustering Test
    if len(all_test_signals) >= 3:
        print_header("LAYER 5: Spatial Clustering Test")
        print(f"Testing with {len(all_test_signals)} signals...")
        
        cluster_result = clustering_engine.detect_clusters(
            signals=all_test_signals,
            disease_name="default"
        )
        
        print(f"\nClustering Results:")
        print(f"  Clusters Found: {cluster_result['clusters_found']}")
        print(f"  Cluster Count: {cluster_result['cluster_count']}")
        print(f"  Largest Cluster: {cluster_result['largest_cluster_size']} signals")
        print(f"  Cluster Bonus: {cluster_result['cluster_bonus']:.4f} (+{cluster_result['cluster_bonus']*100:.1f}%)")
        
        if cluster_result.get('clusters'):
            print(f"\n  Cluster Details:")
            for cluster in cluster_result['clusters']:
                print(f"    Cluster {cluster['cluster_id']}: {cluster['size']} signals at ({cluster['center_latitude']:.2f}, {cluster['center_longitude']:.2f})")
    else:
        print_header("LAYER 5: Spatial Clustering")
        print("⚠ Not enough signals with coordinates for clustering test")
    
    # Summary
    print_header("TESTING COMPLETE")
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()


if __name__ == "__main__":
    try:
        test_pipeline()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()




