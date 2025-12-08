"""
Bulk test runner for the disease detection pipeline.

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
import shutil
import time
from datetime import datetime

import pandas as pd

# Add local package path
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

# Try to import pipeline engines
try:
    from engines.extraction import ExtractionEngine
except Exception:
    ExtractionEngine = None

try:
    from engines.normalization import NormalizationEngine
except Exception:
    NormalizationEngine = None

try:
    from engines.credibility import CredibilityEngine
except Exception:
    CredibilityEngine = None

try:
    from engines.bayesian import BayesianEngine
except Exception:
    BayesianEngine = None

try:
    from engines.scoring import ScoringEngine
except Exception:
    ScoringEngine = None

try:
    from engines.clustering import ClusteringEngine
except Exception:
    ClusteringEngine = None

try:
    from models.schemas import ExtractionResult, DiseaseSignal, Location
except Exception:
    ExtractionResult = None
    DiseaseSignal = None
    Location = None

# Gemini for validation mode
try:
    from google import genai
    from google.genai import types
    from config import GEMINI_API_KEY
    GEMINI_AVAILABLE = True
except Exception:
    GEMINI_AVAILABLE = False
    GEMINI_API_KEY = None


# ---------------------- Fallback extractor ----------------------
def simple_rule_extractor(title: str, text: str):
    """Simple heuristic extractor when Gemini not available."""
    lower = text.lower()
    disease_guess = "Unknown"
    severity = "low"
    status = "suspected"
    key_phrases = []

    if any(k in lower for k in ["discharge", "yellow discharge", "pus", "foul smell"]):
        disease_guess = "Sexually Transmitted Infection"
        key_phrases.append("discharge")
    if any(k in lower for k in ["burning", "burning sensation", "pain while urinating"]):
        disease_guess = "Urogenital Infection"
        key_phrases.append("dysuria")
    if any(k in lower for k in ["itch", "itching", "pruritus"]):
        disease_guess = "Possible STI / Dermatosis"
        key_phrases.append("itching")
    if any(k in lower for k in ["warts", "hpv", "genital wart"]):
        disease_guess = "HPV (suspected)"
        key_phrases.append("warts")
    if any(k in lower for k in ["blister", "herpes", "vesicle", "painful blisters"]):
        disease_guess = "Herpes"
        severity = "medium"
        key_phrases.append("vesicles")
    if any(k in lower for k in ["partner tested positive", "partner positive", "partner had chlamydia"]):
        key_phrases.append("partner_positive")
    if any(k in lower for k in ["fever", "low-grade fever", "mild fever"]):
        key_phrases.append("fever")

    if DiseaseSignal is not None and Location is not None and ExtractionResult is not None:
        loc = Location(name="", type="country", country="")
        sig = DiseaseSignal(
            disease_name=disease_guess,
            disease_aliases=[],
            locations=[loc],
            severity=severity,
            case_count=1,
            death_count=None,
            status=status,
            time_reference="",
            key_phrases=key_phrases
        )
        result = ExtractionResult(is_health_related=True, signals=[sig], confidence=0.6)
        return result

    return {"is_health_related": True, "signals": [{
        "disease_name": disease_guess,
        "disease_aliases": [],
        "locations": [{"name": "", "type": "country", "country": ""}],
        "severity": severity,
        "case_count": 1,
        "death_count": None,
        "status": status,
        "time_reference": "",
        "key_phrases": key_phrases
    }], "confidence": 0.6}


# ---------------------- TEST MODE ----------------------

def run_test_mode(csv_path: str):
    """Run pipeline analysis on test cases, skipping rows with existing results."""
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

    # Initialize engines
    extraction_engine = None
    normalization_engine = None
    credibility_engine = None
    bayesian_engine = None
    scoring_engine = None

    if ExtractionEngine is not None:
        try:
            extraction_engine = ExtractionEngine()
        except Exception as e:
            print(f"Warning: ExtractionEngine unavailable ({e}), using fallback")
            extraction_engine = None

    if NormalizationEngine is not None:
        try:
            normalization_engine = NormalizationEngine()
            csv_db = os.path.join(os.path.dirname(__file__), "data", "icd11_diseases.csv")
            if os.path.exists(csv_db):
                try:
                    normalization_engine.load_diseases_from_csv(csv_db)
                except Exception:
                    pass
        except Exception as e:
            print(f"Warning: NormalizationEngine init failed: {e}")
            normalization_engine = None

    if CredibilityEngine is not None:
        try:
            credibility_engine = CredibilityEngine()
        except Exception:
            credibility_engine = None

    if BayesianEngine is not None:
        try:
            bayesian_engine = BayesianEngine()
        except Exception:
            bayesian_engine = None

    if ScoringEngine is not None:
        try:
            scoring_engine = ScoringEngine()
        except Exception:
            scoring_engine = None

    processed_count = 0
    skipped_count = 0

    for idx, row in df.iterrows():
        # Skip if row already has results
        if pd.notna(row.get("top_disease")) and str(row.get("top_disease")).strip() != "":
            skipped_count += 1
            continue

        try:
            text = row.get("text") or row.get("summary") or ""
            title = row.get("title") or f"Case {row.get('case_id', idx+1)}"

            # Extraction
            if extraction_engine is not None:
                try:
                    extraction_result = extraction_engine.extract_from_text(title=title, content=text, source="BulkTest")
                except Exception as e:
                    print(f"Extraction error for row {idx}: {e}")
                    extraction_result = simple_rule_extractor(title, text)
            else:
                extraction_result = simple_rule_extractor(title, text)

            # Parse result
            is_health = False
            signals = []
            confidence = None
            if hasattr(extraction_result, "is_health_related"):
                is_health = extraction_result.is_health_related
                signals = list(extraction_result.signals)
                confidence = float(getattr(extraction_result, "confidence", 0.0))
            elif isinstance(extraction_result, dict):
                is_health = extraction_result.get("is_health_related", False)
                signals = extraction_result.get("signals", [])
                confidence = float(extraction_result.get("confidence", 0.0))

            df.at[idx, "is_health_related"] = is_health
            df.at[idx, "extraction_confidence"] = confidence
            df.at[idx, "signals_count"] = len(signals)

            if len(signals) == 0:
                df.at[idx, "top_disease"] = ""
                processed_count += 1
                continue

            signal = signals[0]

            def get_attr(obj, name, default=None):
                if obj is None:
                    return default
                if isinstance(obj, dict):
                    return obj.get(name, default)
                return getattr(obj, name, default)

            disease_name = get_attr(signal, "disease_name", "")
            aliases = get_attr(signal, "disease_aliases", []) or []
            locations = get_attr(signal, "locations", []) or []
            severity = get_attr(signal, "severity", "medium")
            case_count = get_attr(signal, "case_count", None)
            death_count = get_attr(signal, "death_count", None)
            status = get_attr(signal, "status", "suspected")
            key_phrases = get_attr(signal, "key_phrases", []) or []

            # Normalization
            icd_code = ""
            normalized_locations = []
            disease_metadata = {}
            if normalization_engine is not None:
                try:
                    disease_metadata, normalized_locations = normalization_engine.normalize_signal(signal)
                    if disease_metadata:
                        icd_code = str(disease_metadata.get("icd_code", ""))
                except Exception as e:
                    print(f"Normalization error row {idx}: {e}")
            else:
                if isinstance(locations, list) and len(locations) > 0:
                    loc0 = locations[0]
                    if isinstance(loc0, dict):
                        normalized_locations = [{
                            "name": loc0.get("name", ""),
                            "country": loc0.get("country", ""),
                            "latitude": None,
                            "longitude": None
                        }]
                    else:
                        normalized_locations = [{"name": "", "country": "", "latitude": None, "longitude": None}]

            location_name = normalized_locations[0]["name"] if normalized_locations else ""
            loc_str = ", ".join([f"{l.get('name','')}{(' ('+l.get('country','')+')') if l.get('country') else ''}" for l in normalized_locations]) if normalized_locations else ""

            # Credibility
            final_cred = 0.5
            if credibility_engine is not None:
                try:
                    cred_result = credibility_engine.calculate_credibility(
                        source_name="BulkTest",
                        source_credibility=int(row.get("source_credibility", 80) or 80),
                        signal_data={
                            "location_name": location_name,
                            "case_count": case_count,
                            "death_count": death_count,
                            "time_reference": get_attr(signal, "time_reference", "")
                        },
                        corroboration_count=1
                    )
                    final_cred = float(cred_result.get("final_credibility", 0.5))
                except Exception as e:
                    print(f"Credibility error row {idx}: {e}")

            # Bayesian
            outbreak_prob = 0.0
            if bayesian_engine is not None:
                try:
                    bayes_result = bayesian_engine.calculate_outbreak_probability(
                        disease_metadata=disease_metadata or {},
                        signal_data={
                            "case_count": case_count,
                            "death_count": death_count,
                            "severity": severity,
                            "status": status,
                            "credibility_score": final_cred
                        },
                        location=location_name or "",
                        current_date=datetime.now()
                    )
                    outbreak_prob = float(bayes_result.get("outbreak_probability", 0.0))
                except Exception as e:
                    print(f"Bayesian error row {idx}: {e}")

            # Scoring
            final_score = 0.0
            classification = ""
            if scoring_engine is not None:
                try:
                    disease_severity_score = scoring_engine.calculate_disease_severity_score(disease_metadata or {})
                    population_impact = scoring_engine.calculate_population_impact_score(location=location_name or "", case_count=case_count)
                    mcda = scoring_engine.calculate_final_risk_score(
                        outbreak_probability=outbreak_prob,
                        disease_severity=disease_severity_score,
                        population_impact=population_impact,
                        signal_quality=final_cred,
                        spatial_cluster_bonus=0.0
                    )
                    final_score = float(mcda.get("final_score", 0.0))
                    classification = scoring_engine.classify_score(final_score)
                except Exception as e:
                    print(f"Scoring error row {idx}: {e}")

            # Write outputs
            df.at[idx, "top_disease"] = disease_name
            df.at[idx, "icd_code"] = icd_code
            df.at[idx, "locations"] = loc_str
            df.at[idx, "credibility"] = final_cred
            df.at[idx, "outbreak_probability"] = outbreak_prob
            df.at[idx, "final_risk_score"] = final_score
            df.at[idx, "classification"] = classification
            df.at[idx, "key_phrases"] = json.dumps(key_phrases)

            processed_count += 1
            if processed_count % 10 == 0:
                print(f"Processed {processed_count} rows...")

        except Exception as e:
            print(f"Error processing row {idx}: {e}")
            traceback.print_exc()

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

    # Filter rows that need validation (have top_disease but no correctness_score)
    # Check for both NaN and empty string values
    has_disease = (pd.notna(df.get("top_disease"))) & (df.get("top_disease").astype(str).str.strip() != "")
    
    # Missing correctness: either NaN, empty string, or 0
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
