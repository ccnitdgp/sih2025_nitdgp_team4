"""
Extraction Engine
Uses Google Gemini LLM to extract disease signals from news articles

This engine analyzes news article text and extracts structured information
about disease outbreaks, including disease names, locations, severity, 
case counts, and more.
"""

import os
import sys
import json
from typing import Optional, List, Dict

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai
from google.genai import types

from config import GEMINI_API_KEY, GEMINI_MODEL
from models.schemas import Article, ExtractionResult, DiseaseSignal, Location


# System prompt for disease extraction
SYSTEM_PROMPT = """You are an expert epidemiological analyst specializing in extracting disease outbreak information from news articles and health reports.

Your task is to analyze text and extract structured information about disease outbreaks, health emergencies, and epidemiological events.

IMPORTANT RULES:
1. If a disease name is explicitly mentioned, use that exact name
2. If only symptoms are mentioned (e.g., "fever, vomiting, stomach ache"), infer the most likely disease(s) based on the symptom pattern
3. For symptom-based inputs, use common disease names that match the symptoms (e.g., "Dengue fever", "Gastroenteritis", "Food poisoning")
4. If information is not mentioned, use null/empty values
5. Be conservative with severity assessments - only mark as "critical" if explicitly stated
6. Extract ALL diseases mentioned or inferred, even if briefly
7. Extract ALL locations mentioned in relation to diseases or symptoms
8. If no disease-related information is found, set is_health_related to false

OUTPUT FORMAT (JSON):
{
    "is_health_related": boolean,
    "signals": [
        {
            "disease_name": "exact disease name",
            "disease_aliases": ["alternative names", "scientific names"],
            "locations": [
                {
                    "name": "city/region name",
                    "type": "city|state|country|region",
                    "country": "country name"
                }
            ],
            "severity": "low|medium|high|critical",
            "case_count": number or null,
            "death_count": number or null,
            "status": "suspected|confirmed|ongoing|contained",
            "time_reference": "when mentioned (e.g., 'past week', 'since January')",
            "key_phrases": ["outbreak", "emergency declared", etc.]
        }
    ],
    "confidence": 0.0-1.0
}

SEVERITY GUIDELINES:
- low: routine health news, minor cases, research updates
- medium: notable increase in cases, health advisories
- high: significant outbreak, multiple regions affected, emergency response
- critical: major epidemic, WHO/CDC alerts, widespread impact

STATUS GUIDELINES:
- suspected: unconfirmed reports, possible cases
- confirmed: officially confirmed outbreak
- ongoing: active outbreak situation
- contained: outbreak under control or ended"""


# Few-shot examples for better extraction
FEW_SHOT_EXAMPLES = """
EXAMPLE 1 - NEWS ARTICLE:
Article: "WHO reports 150 new cholera cases in Lagos, Nigeria over the past week, with 12 deaths. Emergency response teams have been deployed."
Output:
{
    "is_health_related": true,
    "signals": [
        {
            "disease_name": "Cholera",
            "disease_aliases": ["cholera outbreak", "Vibrio cholerae"],
            "locations": [{"name": "Lagos", "type": "city", "country": "Nigeria"}],
            "severity": "high",
            "case_count": 150,
            "death_count": 12,
            "status": "ongoing",
            "time_reference": "past week",
            "key_phrases": ["emergency response teams deployed"]
        }
    ],
    "confidence": 0.95
}

EXAMPLE 2 - SYMPTOM DESCRIPTION:
Article: "Patient visited Maharashtra 3 days ago for a wedding. Since then experiencing high fever, severe stomach ache, vomiting, and diarrhea."
Output:
{
    "is_health_related": true,
    "signals": [
        {
            "disease_name": "Gastroenteritis",
            "disease_aliases": ["acute gastroenteritis", "stomach flu"],
            "locations": [{"name": "Maharashtra", "type": "state", "country": "India"}],
            "severity": "medium",
            "case_count": 1,
            "death_count": null,
            "status": "suspected",
            "time_reference": "3 days ago",
            "key_phrases": ["high fever", "stomach ache", "vomiting", "diarrhea"]
        },
        {
            "disease_name": "Food poisoning",
            "disease_aliases": ["foodborne illness"],
            "locations": [{"name": "Maharashtra", "type": "state", "country": "India"}],
            "severity": "medium",
            "case_count": 1,
            "death_count": null,
            "status": "suspected",
            "time_reference": "3 days ago",
            "key_phrases": ["wedding", "stomach ache", "vomiting"]
        }
    ],
    "confidence": 0.75
}

EXAMPLE 3 - SYMPTOM DESCRIPTION (INDIVIDUAL):
Article: "Patient has persistent cough, night sweats, weight loss, and fatigue for 2 weeks. Recently traveled to rural India."
Output:
{
    "is_health_related": true,
    "signals": [
        {
            "disease_name": "Tuberculosis",
            "disease_aliases": ["TB", "pulmonary tuberculosis"],
            "locations": [{"name": "India", "type": "country", "country": "India"}],
            "severity": "medium",
            "case_count": 1,
            "death_count": null,
            "status": "suspected",
            "time_reference": "2 weeks",
            "key_phrases": ["persistent cough", "night sweats", "weight loss", "rural travel"]
        }
    ],
    "confidence": 0.80
}

EXAMPLE 4 - NEWS ARTICLE (OUTBREAK):
Article: "Health officials in India and Bangladesh report rising dengue and chikungunya cases as monsoon season continues. Over 5,000 dengue cases and 800 chikungunya cases reported."
Output:
{
    "is_health_related": true,
    "signals": [
        {
            "disease_name": "Dengue",
            "disease_aliases": ["dengue fever", "breakbone fever"],
            "locations": [
                {"name": "India", "type": "country", "country": "India"},
                {"name": "Bangladesh", "type": "country", "country": "Bangladesh"}
            ],
            "severity": "high",
            "case_count": 5000,
            "death_count": null,
            "status": "ongoing",
            "time_reference": "monsoon season",
            "key_phrases": ["rising cases"]
        },
        {
            "disease_name": "Chikungunya",
            "disease_aliases": ["chikungunya fever"],
            "locations": [
                {"name": "India", "type": "country", "country": "India"},
                {"name": "Bangladesh", "type": "country", "country": "Bangladesh"}
            ],
            "severity": "medium",
            "case_count": 800,
            "death_count": null,
            "status": "ongoing",
            "time_reference": "monsoon season",
            "key_phrases": ["rising cases"]
        }
    ],
    "confidence": 0.90
}

EXAMPLE 5 - NOT HEALTH RELATED:
Article: "Stock market reaches record high as investors remain optimistic about economic recovery."
Output:
{
    "is_health_related": false,
    "signals": [],
    "confidence": 0.98
}

IMPORTANT NOTES FOR SYMPTOM-BASED INPUTS:
- Generate differential diagnoses (2-3 most likely diseases)
- Set case_count to 1 for individual patient descriptions
- Use "suspected" status (diagnosis not confirmed)
- Extract symptoms as key_phrases
- Consider geographic disease prevalence
- Match incubation periods with timeline
"""


class ExtractionEngine:
    """
    Extracts disease signals from news articles using Gemini LLM
    """
    
    def __init__(self, api_key: str = None, model: str = None):
        """
        Initialize the extraction engine
        
        Args:
            api_key: Gemini API key. Uses GEMINI_API_KEY from config if not provided.
            model: Model name to use. Uses GEMINI_MODEL from config if not provided.
        """
        self.api_key = api_key or GEMINI_API_KEY
        self.model = model or GEMINI_MODEL
        
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY must be set in environment variables or passed to constructor")
        
        self.client = genai.Client(api_key=self.api_key)
    
    def extract_signals(self, article: Article) -> ExtractionResult:
        """
        Extract disease signals from an article
        
        Args:
            article: Article object to analyze
            
        Returns:
            ExtractionResult with extracted signals
        """
        # Build the prompt
        article_text = f"Title: {article.title}\n"
        if article.summary:
            article_text += f"Content: {article.summary}\n"
        article_text += f"Source: {article.source_name}"
        
        user_prompt = f"""Analyze the following news article and extract disease outbreak information.

{article_text}

Respond with ONLY valid JSON matching the specified format. No additional text."""

        try:
            # Create content for Gemini
            contents = [
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(text=user_prompt),
                    ],
                ),
            ]
            
            # Configure generation with system instruction
            generate_content_config = types.GenerateContentConfig(
                system_instruction=[
                    types.Part.from_text(text=SYSTEM_PROMPT + "\n\n" + FEW_SHOT_EXAMPLES),
                ],
                temperature=0.1,  # Low temperature for consistent extraction
                max_output_tokens=2000,
            )
            
            # Generate response
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=generate_content_config,
            )
            
            # Parse the response
            return self._parse_response(response.text)
            
        except Exception as e:
            print(f"    Extraction error: {str(e)}")
            return ExtractionResult(
                is_health_related=False,
                signals=[],
                confidence=0.0
            )
    
    def _parse_response(self, response_text: str) -> ExtractionResult:
        """
        Parse Gemini response into ExtractionResult
        
        Args:
            response_text: Raw text response from Gemini
            
        Returns:
            ExtractionResult object
        """
        try:
            # Clean up the response (remove markdown code blocks if present)
            text = response_text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            
            # Parse JSON
            data = json.loads(text)
            
            # Build signals list
            signals = []
            for signal_data in data.get("signals", []):
                locations = []
                for loc_data in signal_data.get("locations", []):
                    # Handle None values from LLM
                    loc_name = loc_data.get("name") or ""
                    loc_type = loc_data.get("type") or "country"
                    loc_country = loc_data.get("country") or ""
                    
                    locations.append(Location(
                        name=loc_name,
                        type=loc_type,
                        country=loc_country
                    ))
                
                # Handle None values from LLM (convert to defaults)
                time_ref = signal_data.get("time_reference") or ""
                disease_aliases = signal_data.get("disease_aliases") or []
                key_phrases = signal_data.get("key_phrases") or []
                
                signal = DiseaseSignal(
                    disease_name=signal_data.get("disease_name") or "",
                    disease_aliases=disease_aliases,
                    locations=locations,
                    severity=signal_data.get("severity") or "low",
                    case_count=signal_data.get("case_count"),
                    death_count=signal_data.get("death_count"),
                    status=signal_data.get("status") or "suspected",
                    time_reference=time_ref,
                    key_phrases=key_phrases
                )
                signals.append(signal)
            
            return ExtractionResult(
                is_health_related=data.get("is_health_related", False),
                signals=signals,
                confidence=data.get("confidence", 0.5)
            )
            
        except json.JSONDecodeError as e:
            print(f"    JSON parse error: {str(e)}")
            print(f"    Response was: {response_text[:200]}...")
            return ExtractionResult(
                is_health_related=False,
                signals=[],
                confidence=0.0
            )
        except Exception as e:
            print(f"    Parse error: {str(e)}")
            return ExtractionResult(
                is_health_related=False,
                signals=[],
                confidence=0.0
            )
    
    def extract_from_text(self, title: str, content: str, source: str = "Unknown") -> ExtractionResult:
        """
        Extract signals from raw text (convenience method)
        
        Args:
            title: Article title
            content: Article content
            source: Source name
            
        Returns:
            ExtractionResult with extracted signals
        """
        article = Article(
            url="",
            title=title,
            summary=content,
            source_name=source,
            source_credibility=80
        )
        return self.extract_signals(article)
    
    def extract_batch(self, articles_data: List[Dict]) -> List[ExtractionResult]:
        """
        Extract signals from multiple articles in a single API call (batch processing)
        
        Args:
            articles_data: List of dicts with 'title', 'content', 'source' keys
            
        Returns:
            List of ExtractionResult objects
        """
        if not articles_data:
            return []
        
        # Build batch prompt
        batch_prompt = f"""Extract disease information from these {len(articles_data)} medical cases/articles.

For each case, respond with the same JSON structure.

"""
        
        for i, article_data in enumerate(articles_data, 1):
            batch_prompt += f"""
CASE {i}:
Title: {article_data['title']}
Text: {article_data['content']}

---
"""
        
        batch_prompt += f"""
Respond with a JSON array of {len(articles_data)} extraction results:

[
  {{
    "is_health_related": true/false,
    "signals": [...],
    "confidence": 0.0-1.0
  }},
  ...
]

Use the same JSON structure as defined in the system prompt for each extraction result."""

        try:
            # Create content for Gemini
            contents = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=batch_prompt)],
                ),
            ]
            
            # Generate response
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=self.config,
            )
            
            # Parse response
            response_text = response.text.strip()
            
            # Clean markdown formatting
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parse JSON array
            batch_results = json.loads(response_text)
            
            # Convert each result to ExtractionResult
            extraction_results = []
            for result_data in batch_results:
                extraction_results.append(self._parse_extraction_result(result_data))
            
            return extraction_results
            
        except Exception as e:
            print(f"Batch extraction error: {e}")
            # Fallback: process individually
            return [self.extract_from_text(a['title'], a['content'], a['source']) for a in articles_data]


def get_extraction_engine() -> ExtractionEngine:
    """Get an ExtractionEngine instance"""
    return ExtractionEngine()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    from datetime import datetime
    
    print("=" * 60)
    print("Extraction Engine Test")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Test articles
    test_articles = [
        {
            "title": "WHO reports cholera outbreak in Nigeria",
            "content": "The World Health Organization has confirmed 250 new cholera cases in Lagos, Nigeria over the past two weeks. At least 15 deaths have been reported. Emergency medical teams have been deployed to affected areas.",
            "source": "WHO News"
        },
        {
            "title": "Stock Markets Rally Amid Economic Recovery",
            "content": "Global stock markets reached new highs today as investors responded positively to economic recovery data.",
            "source": "Financial Times"
        },
        {
            "title": "Dengue cases surge in Southeast Asia",
            "content": "Thailand and Vietnam are experiencing a significant increase in dengue fever cases as the rainy season continues. Over 10,000 cases have been reported in Thailand alone.",
            "source": "CDC Updates"
        }
    ]
    
    try:
        engine = ExtractionEngine()
        
        for i, test in enumerate(test_articles, 1):
            print(f"\nTest {i}: {test['title']}")
            print("-" * 50)
            
            result = engine.extract_from_text(
                title=test["title"],
                content=test["content"],
                source=test["source"]
            )
            
            print(f"Is health related: {result.is_health_related}")
            print(f"Confidence: {result.confidence}")
            print(f"Signals found: {len(result.signals)}")
            
            for j, signal in enumerate(result.signals, 1):
                print(f"\n  Signal {j}:")
                print(f"    Disease: {signal.disease_name}")
                print(f"    Severity: {signal.severity}")
                print(f"    Status: {signal.status}")
                print(f"    Cases: {signal.case_count}")
                print(f"    Deaths: {signal.death_count}")
                print(f"    Locations: {[loc.name for loc in signal.locations]}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        print("Make sure GEMINI_API_KEY is set in your .env file")
    
    print()
    print("=" * 60)
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
