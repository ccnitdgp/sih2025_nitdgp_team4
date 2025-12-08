"""
Bulk test runner for the disease detection pipeline.

Uses the SAME core pipeline logic as run_detection.py and test_pipeline.py

Two modes:
  --test      Run pipeline analysis on all cases (skips rows with existing results)
  --validate  Use Gemini to validate outputs in batches of 10

Usage: 
  python bulk_test_pipeline.py --test
  python bulk_test_pipeline.py --validate
"""

import os
import sys
import json
import traceback
from datetime import datetime

import pandas as pd

# Add local package path
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from engines.extraction import ExtractionEngine
from engines.normalization import NormalizationEngine
from engines.credibility import CredibilityEngine
from engines.bayesian import BayesianEngine
from engines.scoring import ScoringEngine

# Gemini for validation mode
try:
    from google import genai
    from google.genai import types
    from config import GEMINI_API_KEY
    GEMINI_AVAILABLE = True
except Exception:
    GEMINI_AVAILABLE = False
    GEMINI_API_KEY = None


# ---------------------- TEST MODE ----------------------

def run_test_mode(csv_path: str):
    """Run pipeline analysis on test cases using the SAME logic as test_pipeline.py"""
    df = pd.read_csv(csv_path)

    # Prepare result columns
    out_columns = [
        "is_health_related",
        "extraction_confidence",
        "signals_count",
        "top_disease",
        "icd_code",
        "locations",
        "credibility",
        "outbreak_probability",
        "final_risk_score",
        "classification",
        "key_phrases"
    ]

    for col in out_columns:
        if col not in df.columns:
            df[col] = ""

    # Initialize ALL engines (same as test_pipeline.py)
    print("Initializing ALL Engines (5 Layers)...")
    
    extraction_engine = ExtractionEngine()
    print("✓ Extraction Engine loaded")
    
    normalization_engine = NormalizationEngine()
    csv_db = os.path.join(os.path.dirname(__file__), "data", "icd11_diseases.csv")
    if os.path.exists(csv_db):
        normalization_engine.load_diseases_from_csv(csv_db)
        print("✓ Normalization Engine loaded with disease database")
    else:
        print("⚠ Warning: Disease CSV not found")
    
    credibility_engine = CredibilityEngine()
    print("✓ Layer 1: Credibility Engine (RELIANCE)")
    
    bayesian_engine = BayesianEngine()
    print("✓ Layer 2: Bayesian Risk Assessment")
    
    scoring_engine = ScoringEngine()
    print("✓ Layer 3: MCDA/AHP Scoring Engine")
    
    print("\n✓ All engines initialized successfully!\n")

    processed_count = 0
    skipped_count = 0
    
    # Filter rows that need processing
    rows_to_process = []
    for idx, row in df.iterrows():
        if pd.notna(row.get("top_disease")) and str(row.get("top_disease")).strip() != "":
            skipped_count += 1
        else:
            rows_to_process.append((idx, row))
    
    print(f"Found {len(rows_to_process)} rows to process\n")
    
    # Process in batches of 5
    batch_size = 5
    for batch_start in range(0, len(rows_to_process), batch_size):
        batch_end = min(batch_start + batch_size, len(rows_to_process))
        batch = rows_to_process[batch_start:batch_end]
        
        print(f"Processing batch {batch_start//batch_size + 1} (cases {batch_start+1}-{batch_end})...")
        
        # STEP 1: Batch Extraction (5 cases in one API call)
        batch_results = extraction_engine.extract_batch([
            {
                "title": row.get("title") or f"Case {row.get('case_id', idx+1)}",
                "content": row.get("text") or row.get("summary") or "",
                "source": "BulkTest"
            }
            for idx, row in batch
        ])
        
        # Process each result in the batch
        for i, (idx, row) in enumerate(batch):
            try:
                extraction_result = batch_results[i]
                
                # Record extraction results
                df.at[idx, "is_health_related"] = extraction_result.is_health_related
                df.at[idx, "extraction_confidence"] = extraction_result.confidence
                df.at[idx, "signals_count"] = len(extraction_result.signals)

                if not extraction_result.is_health_related or len(extraction_result.signals) == 0:
                    df.at[idx, "top_disease"] = ""
                    processed_count += 1
                    continue

                # Process first signal (same logic as test_pipeline.py)
                signal = extraction_result.signals[0]

                # STEP 2: Normalization
                disease_match = normalization_engine.normalize_disease(
                    signal.disease_name,
                    signal.disease_aliases
                )
                
                if not disease_match:
                    df.at[idx, "top_disease"] = signal.disease_name
                    df.at[idx, "icd_code"] = ""
                    processed_count += 1
                    continue
                
                icd_code = disease_match.get("icd_code", "")
                
                # Normalize locations
                locations = []
                if signal.locations:
                    for loc in signal.locations:
                        loc_result = normalization_engine.normalize_location(loc)
                        locations.append(loc_result)
                
                location_name = locations[0]['name'] if locations else ""
                loc_str = ", ".join([f"{l.get('name','')}{(' ('+l.get('country','')+')') if l.get('country') else ''}" for l in locations]) if locations else ""

                # STEP 3: Layer 1 - Credibility Scoring (same as test_pipeline.py)
                signal_data = {
                    "location_name": location_name,
                    "case_count": signal.case_count,
                    "death_count": signal.death_count,
                    "time_reference": signal.time_reference
                }
                
                credibility_result = credibility_engine.calculate_credibility(
                    source_name="BulkTest",
                    source_credibility=int(row.get("source_credibility", 80) or 80),
                    signal_data=signal_data,
                    corroboration_count=1
                )
                
                final_cred = credibility_result['final_credibility']

                # STEP 4: Layer 2 - Bayesian Risk Assessment (same as test_pipeline.py)
                signal_data_bayesian = {
                    "case_count": signal.case_count,
                    "death_count": signal.death_count,
                    "severity": signal.severity,
                    "status": signal.status,
                    "credibility_score": final_cred
                }
                
                bayesian_result = bayesian_engine.calculate_outbreak_probability(
                    disease_metadata=disease_match,
                    signal_data=signal_data_bayesian,
                    location=location_name,
                    current_date=datetime.now()
                )
                
                outbreak_prob = bayesian_result['outbreak_probability']

                # STEP 5: Layer 3 - MCDA/AHP Scoring (same as test_pipeline.py)
                disease_severity = scoring_engine.calculate_disease_severity_score(disease_match)
                population_impact = scoring_engine.calculate_population_impact_score(
                    location=location_name,
                    case_count=signal.case_count
                )
                
                mcda_result = scoring_engine.calculate_final_risk_score(
                    outbreak_probability=outbreak_prob,
                    disease_severity=disease_severity,
                    population_impact=population_impact,
                    signal_quality=final_cred,
                    spatial_cluster_bonus=0.0
                )
                
                final_score = mcda_result['final_score']
                classification = scoring_engine.classify_score(final_score)

                # Write outputs
                df.at[idx, "top_disease"] = signal.disease_name
                df.at[idx, "icd_code"] = icd_code
                df.at[idx, "locations"] = loc_str
                df.at[idx, "credibility"] = final_cred
                df.at[idx, "outbreak_probability"] = outbreak_prob
                df.at[idx, "final_risk_score"] = final_score
                df.at[idx, "classification"] = classification
                df.at[idx, "key_phrases"] = json.dumps(signal.key_phrases)

                processed_count += 1
                
            except Exception as e:
                print(f"Error processing case {idx}: {e}")
                traceback.print_exc()
        
        if processed_count % 10 == 0:
            print(f"Processed {processed_count} rows...")

    df.to_csv(csv_path, index=False)
    print(f"\n--test mode complete:")
    print(f"  Processed: {processed_count}")
    print(f"  Skipped (already analyzed): {skipped_count}")
    print(f"  Results saved to {csv_path}")


# ---------------------- VALIDATE MODE ----------------------

def run_validate_mode(csv_path: str):
    """Use Gemini to validate outputs in batches of 10."""
    if not GEMINI_AVAILABLE or not GEMINI_API_KEY:
        print("Error: Gemini API not available for validation mode.")
        print("Ensure GEMINI_API_KEY is set in config.py or environment.")
        return

    df = pd.read_csv(csv_path)

    # Add validation columns if not present
    val_columns = ["correctness_score", "severity_level", "is_rare"]
    for col in val_columns:
        if col not in df.columns:
            df[col] = ""

    # Filter rows that need validation
    has_disease = (pd.notna(df.get("top_disease"))) & (df.get("top_disease").astype(str).str.strip() != "")
    
    if "correctness_score" in df.columns:
        missing_correctness = (
            (pd.isna(df["correctness_score"])) | 
            (df["correctness_score"].astype(str).str.strip() == "")
        )
    else:
        missing_correctness = pd.Series([True] * len(df))
    
    needs_validation = df[has_disease & missing_correctness]

    if len(needs_validation) == 0:
        print("No rows need validation. All analyzed rows already validated.")
        return

    print(f"Found {len(needs_validation)} rows needing validation.")
    print(f"Case IDs to validate: {sorted(needs_validation['case_id'].tolist())}")
    
    # Initialize Gemini client
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"Failed to initialize Gemini client: {e}")
        return

    # Process in batches of 10
    batch_size = 10
    validated_count = 0

    for batch_start in range(0, len(needs_validation), batch_size):
        batch_end = min(batch_start + batch_size, len(needs_validation))
        batch_df = needs_validation.iloc[batch_start:batch_end]
        
        print(f"\nValidating batch {batch_start//batch_size + 1} (rows {batch_start+1}-{batch_end})...")

        # Build batch prompt
        batch_data = []
        for _, row in batch_df.iterrows():
            batch_data.append({
                "case_id": row.get("case_id"),
                "input_text": row.get("text", ""),
                "detected_disease": row.get("top_disease", ""),
                "icd_code": row.get("icd_code", ""),
                "severity": row.get("classification", "")
            })

        prompt = f"""You are a medical AI validator. Review the following {len(batch_data)} disease detection results.

For each case, provide:
1. correctness_score (0-100): How accurate is the detected disease given the symptoms?
2. severity_level (low/medium/high): Clinical severity of the detected condition
3. is_rare (true/false): Is this a rare/hard-to-detect condition?

Input-Output pairs:
"""
        for i, item in enumerate(batch_data, 1):
            prompt += f"\n{i}. Case ID: {item['case_id']}\n"
            prompt += f"   Input: {item['input_text'][:200]}...\n"
            prompt += f"   Output: Disease={item['detected_disease']}, ICD={item['icd_code']}, Severity={item['severity']}\n"

        prompt += """\n\nRespond with ONLY valid JSON array format:
[
  {"case_id": 1, "correctness_score": 85, "severity_level": "medium", "is_rare": false},
  {"case_id": 2, "correctness_score": 90, "severity_level": "high", "is_rare": true},
  ...
]"""

        try:
            # Call Gemini
            contents = [types.Content(role="user", parts=[types.Part.from_text(text=prompt)])]
            config = types.GenerateContentConfig(temperature=0.1, max_output_tokens=2000)
            
            response = client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=contents,
                config=config
            )

            # Parse response
            response_text = response.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()

            validations = json.loads(response_text)

            # Apply validations to dataframe
            for val in validations:
                case_id = val.get("case_id")
                correctness = val.get("correctness_score", 0)
                severity = val.get("severity_level", "medium")
                is_rare = val.get("is_rare", False)

                # Find row with this case_id
                mask = df["case_id"] == case_id
                if mask.any():
                    df.loc[mask, "correctness_score"] = correctness
                    df.loc[mask, "severity_level"] = severity
                    df.loc[mask, "is_rare"] = is_rare
                    validated_count += 1

            print(f"  Validated {len(validations)} cases in this batch.")

        except Exception as e:
            print(f"Error validating batch: {e}")
            traceback.print_exc()

    df.to_csv(csv_path, index=False)
    print(f"\n--validate mode complete:")
    print(f"  Validated: {validated_count} rows")
    print(f"  Results saved to {csv_path}")


# ---------------------- MAIN ----------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python bulk_test_pipeline.py --test")
        print("  python bulk_test_pipeline.py --validate")
        sys.exit(1)

    mode = sys.argv[1]
    csv_path = os.path.join(os.path.dirname(__file__), "test_cases.csv")

    if not os.path.exists(csv_path):
        print(f"Input CSV not found: {csv_path}")
        sys.exit(1)

    if mode == "--test":
        run_test_mode(csv_path)
    elif mode == "--validate":
        run_validate_mode(csv_path)
    else:
        print(f"Unknown mode: {mode}")
        print("Use --test or --validate")
        sys.exit(1)
