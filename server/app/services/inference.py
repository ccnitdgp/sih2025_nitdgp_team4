"""
Inference Engine Service - AI-powered disease detection using Google Gemini.
Analyzes symptoms and health reports to detect diseases and assess outbreak risk.
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)

# System prompt for Gemini
SYSTEM_PROMPT = """You are an expert epidemiological analyst specializing in extracting disease outbreak information from patient symptoms and health reports.

Your task is to analyze text and extract structured information about potential diseases.

IMPORTANT RULES:
1. If a disease name is explicitly mentioned, use that exact name
2. If only symptoms are mentioned, infer the most likely disease(s) based on the symptom pattern
3. For symptom-based inputs, use common disease names that match the symptoms
4. Consider diseases common in India/Kerala: Dengue, Malaria, Typhoid, Chikungunya, Leptospirosis, Hepatitis, TB, COVID-19
5. Be conservative with severity assessments
6. Extract ALL diseases mentioned or inferred
7. If no disease-related information is found, set is_health_related to false

OUTPUT FORMAT (JSON only, no markdown):
{
    "is_health_related": boolean,
    "diseases": [
        {
            "disease_name": "exact disease name",
            "severity": "low|medium|high|critical",
            "risk_score": 0.0-1.0,
            "symptoms_matched": ["list of matching symptoms"],
            "confidence": 0.0-1.0
        }
    ],
    "overall_confidence": 0.0-1.0
}

SEVERITY GUIDELINES:
- low: Minor symptoms, routine health issues
- medium: Notable symptoms requiring attention
- high: Serious symptoms, potential outbreak disease
- critical: Life-threatening, immediate attention needed

RISK SCORE GUIDELINES:
- 0.0-0.3: Low risk
- 0.3-0.5: Medium risk
- 0.5-0.7: High risk
- 0.7-1.0: Critical risk"""


class GeminiInferenceEngine:
    """
    AI-powered disease detection using Google Gemini.
    """
    
    def __init__(self):
        self.initialized = False
        self.client = None
        self.model_name = "gemini-2.0-flash"
        self._gemini_available = False
    
    def initialize(self) -> bool:
        """Initialize the Gemini client."""
        if self.initialized:
            return self._gemini_available
        
        api_key = getattr(settings, 'gemini_api_key', None)
        
        if not api_key:
            logger.warning("GEMINI_API_KEY not set - using fallback inference")
            self.initialized = True
            return False
        
        try:
            from google import genai
            self.genai = genai
            self.client = genai.Client(api_key=api_key)
            self._gemini_available = True
            self.initialized = True
            logger.info("✓ Gemini inference engine initialized")
            return True
        except ImportError:
            logger.warning("google-genai not installed - using fallback inference")
            self.initialized = True
            return False
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}")
            self.initialized = True
            return False
    
    def analyze_symptoms(
        self,
        symptoms: str,
        location: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Analyze symptoms using Gemini AI.
        
        Args:
            symptoms: Text description of symptoms
            location: Optional location for context
            
        Returns:
            Dict with analysis results
        """
        if not self.initialized:
            self.initialize()
        
        if not self._gemini_available:
            return self._fallback_analysis(symptoms)
        
        try:
            start_time = datetime.now()
            
            # Build prompt
            location_context = f"\nLocation context: {location}" if location else ""
            user_prompt = f"""Analyze these symptoms and identify potential diseases:

{symptoms}{location_context}

Respond with ONLY valid JSON matching the specified format. No markdown, no extra text."""

            # Call Gemini
            from google.genai import types
            
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(text=user_prompt)],
                    ),
                ],
                config=types.GenerateContentConfig(
                    system_instruction=[types.Part.from_text(text=SYSTEM_PROMPT)],
                    temperature=0.2,
                    max_output_tokens=1500,
                ),
            )
            
            # Parse response
            result = self._parse_gemini_response(response.text)
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            result["processing_time_ms"] = processing_time
            result["gemini_powered"] = True
            
            logger.info(f"Gemini analysis completed in {processing_time}ms, found {len(result.get('diseases', []))} diseases")
            
            return result
            
        except Exception as e:
            logger.error(f"Gemini analysis error: {e}")
            return self._fallback_analysis(symptoms)
    
    def _parse_gemini_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini JSON response."""
        try:
            # Clean markdown formatting
            text = response_text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            
            data = json.loads(text)
            
            # Transform to our format
            diseases = []
            for d in data.get("diseases", []):
                risk_score = d.get("risk_score", 0.5)
                diseases.append({
                    "disease_name": d.get("disease_name", "Unknown"),
                    "icd_code": None,
                    "matched": True,
                    "severity": d.get("severity", "medium"),
                    "risk_score": risk_score,
                    "risk_level": self._classify_risk(risk_score),
                    "outbreak_probability": risk_score * 0.8,
                    "credibility_score": d.get("confidence", 0.7),
                    "key_phrases": d.get("symptoms_matched", []),
                })
            
            return {
                "success": True,
                "is_health_related": data.get("is_health_related", len(diseases) > 0),
                "confidence": data.get("overall_confidence", 0.7),
                "diseases": diseases,
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response: {e}")
            logger.error(f"Response was: {response_text[:500]}")
            return {
                "success": False,
                "error": "Failed to parse AI response",
                "diseases": [],
            }
    
    def _classify_risk(self, score: float) -> str:
        """Classify risk level from score."""
        if score >= 0.7:
            return "CRITICAL"
        elif score >= 0.5:
            return "HIGH"
        elif score >= 0.3:
            return "MEDIUM"
        return "LOW"
    
    def _fallback_analysis(self, symptoms: str) -> Dict[str, Any]:
        """
        Fallback analysis using keyword matching when Gemini is unavailable.
        """
        symptoms_lower = symptoms.lower()
        
        # Disease patterns for Kerala/India
        disease_patterns = {
            "dengue": {
                "keywords": ["dengue", "platelet", "hemorrhagic", "aedes", "breakbone"],
                "severity": "high",
                "risk_score": 0.75
            },
            "malaria": {
                "keywords": ["malaria", "plasmodium", "mosquito", "chills", "rigors"],
                "severity": "high",
                "risk_score": 0.7
            },
            "typhoid": {
                "keywords": ["typhoid", "salmonella", "enteric", "widal"],
                "severity": "medium",
                "risk_score": 0.6
            },
            "covid-19": {
                "keywords": ["covid", "coronavirus", "sars-cov", "loss of smell", "loss of taste", "anosmia"],
                "severity": "high",
                "risk_score": 0.8
            },
            "tuberculosis": {
                "keywords": ["tb", "tuberculosis", "persistent cough", "night sweats", "hemoptysis"],
                "severity": "high",
                "risk_score": 0.75
            },
            "chikungunya": {
                "keywords": ["chikungunya", "joint pain", "arthralgia"],
                "severity": "medium",
                "risk_score": 0.6
            },
            "leptospirosis": {
                "keywords": ["leptospirosis", "rat fever", "weil", "jaundice fever"],
                "severity": "high",
                "risk_score": 0.7
            },
            "hepatitis": {
                "keywords": ["hepatitis", "jaundice", "liver", "yellow eyes"],
                "severity": "high",
                "risk_score": 0.7
            },
            "gastroenteritis": {
                "keywords": ["diarrhea", "vomiting", "stomach pain", "dehydration", "loose motion"],
                "severity": "medium",
                "risk_score": 0.5
            },
            "food_poisoning": {
                "keywords": ["food poisoning", "contaminated", "nausea vomiting"],
                "severity": "medium",
                "risk_score": 0.5
            },
        }
        
        detected = []
        for disease, pattern in disease_patterns.items():
            for keyword in pattern["keywords"]:
                if keyword in symptoms_lower:
                    detected.append({
                        "disease_name": disease.replace("_", " ").title(),
                        "icd_code": None,
                        "matched": True,
                        "severity": pattern["severity"],
                        "risk_score": pattern["risk_score"],
                        "risk_level": self._classify_risk(pattern["risk_score"]),
                        "outbreak_probability": pattern["risk_score"] * 0.8,
                        "credibility_score": 0.6,
                        "key_phrases": [keyword],
                        "fallback_detection": True
                    })
                    break
        
        return {
            "success": True,
            "is_health_related": len(detected) > 0,
            "confidence": 0.6 if detected else 0.3,
            "diseases": detected,
            "processing_time_ms": 5,
            "fallback_mode": True,
            "gemini_powered": False
        }
    
    def assess_outbreak_risk(
        self,
        disease: str,
        location: str,
        case_count: int,
        time_period_days: int = 7,
    ) -> Dict[str, Any]:
        """
        Assess outbreak risk using Gemini.
        """
        if not self.initialized:
            self.initialize()
        
        if not self._gemini_available:
            base_risk = min(case_count / 100, 1.0)
            return {
                "disease": disease,
                "location": location,
                "case_count": case_count,
                "outbreak_probability": base_risk * 0.7,
                "risk_level": self._classify_risk(base_risk * 0.7),
                "fallback_mode": True,
                "gemini_powered": False
            }
        
        try:
            from google.genai import types
            
            prompt = f"""Assess outbreak risk for:
Disease: {disease}
Location: {location}
Cases in last {time_period_days} days: {case_count}

Respond with JSON only:
{{"outbreak_probability": 0.0-1.0, "risk_level": "LOW|MEDIUM|HIGH|CRITICAL", "factors": ["list of risk factors"], "recommendations": ["list of actions"]}}"""

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[types.Content(role="user", parts=[types.Part.from_text(text=prompt)])],
                config=types.GenerateContentConfig(temperature=0.2, max_output_tokens=500),
            )
            
            # Parse response
            text = response.text.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            
            data = json.loads(text.strip())
            
            return {
                "disease": disease,
                "location": location,
                "case_count": case_count,
                "outbreak_probability": data.get("outbreak_probability", 0.5),
                "risk_level": data.get("risk_level", "MEDIUM"),
                "factors": data.get("factors", []),
                "recommendations": data.get("recommendations", []),
                "gemini_powered": True
            }
            
        except Exception as e:
            logger.error(f"Outbreak assessment error: {e}")
            base_risk = min(case_count / 100, 1.0) * 0.7
            return {
                "disease": disease,
                "location": location,
                "case_count": case_count,
                "outbreak_probability": base_risk,
                "risk_level": self._classify_risk(base_risk),
                "error": str(e),
                "gemini_powered": False
            }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get health status of inference engine."""
        return {
            "initialized": self.initialized,
            "gemini_available": self._gemini_available,
            "model": self.model_name if self._gemini_available else "fallback_keywords",
            "api_key_configured": bool(getattr(settings, 'gemini_api_key', None)),
        }


# Global instance
inference_engine = GeminiInferenceEngine()
