"""
Input Validation Engine
Validates if input text is legitimate before processing

Uses Gemini 2.0 Flash Exp to detect:
- Gibberish/random text
- Spam/meaningless input
- Test strings
- Non-health related content
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai
from google.genai import types
from config import GEMINI_API_KEY


class ValidationEngine:
    """
    Validates input text before processing
    """
    
    def __init__(self, api_key: str = None):
        """Initialize validation engine"""
        self.api_key = api_key or GEMINI_API_KEY
        
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY required for validation")
        
        self.client = genai.Client(api_key=self.api_key)
    
    def validate_input(self, text: str, title: str = "") -> dict:
        """
        Validate if input text is legitimate
        
        Args:
            text: Input text to validate
            title: Optional title
            
        Returns:
            Dictionary with validation result
        """
        # Quick checks first (save API calls)
        if len(text.strip()) < 10:
            return {
                "is_valid": False,
                "reason": "Input too short (minimum 10 characters)",
                "confidence": 1.0
            }
        
        # Check for obvious gibberish patterns
        if self._is_obvious_gibberish(text):
            return {
                "is_valid": False,
                "reason": "Input appears to be random/gibberish text",
                "confidence": 0.95
            }
        
        # Use Gemini for intelligent validation
        return self._gemini_validate(text, title)
    
    def _is_obvious_gibberish(self, text: str) -> bool:
        """
        Quick check for obvious gibberish
        
        Args:
            text: Text to check
            
        Returns:
            True if obviously gibberish
        """
        # Check for excessive consonant clusters
        consonant_cluster_count = 0
        for i in range(len(text) - 3):
            chunk = text[i:i+4].lower()
            vowels = sum(1 for c in chunk if c in 'aeiou')
            if vowels == 0 and chunk.isalpha():
                consonant_cluster_count += 1
        
        # If more than 20% of 4-char chunks have no vowels, likely gibberish
        if len(text) > 20 and consonant_cluster_count > len(text) * 0.15:
            return True
        
        return False
    
    def _gemini_validate(self, text: str, title: str) -> dict:
        """
        Use Gemini to validate input legitimacy
        
        Args:
            text: Text to validate
            title: Optional title
            
        Returns:
            Validation result dictionary
        """
        prompt = f"""Validate if the following text is legitimate health-related content or spam/gibberish.

Title: {title}
Text: {text}

Respond with ONLY a JSON object:
{{
    "is_legitimate": true/false,
    "reason": "brief explanation",
    "confidence": 0.0-1.0
}}

Consider as INVALID if:
- Random characters or gibberish (e.g., "sjdkfjskdjf")
- Test strings (e.g., "test", "asdf", "qwerty")
- Single words without context
- Spam or meaningless text
- Contains disease names but no meaningful context

Consider as VALID if:
- Coherent sentences about health topics
- News articles about diseases
- Symptom descriptions with context
- Medical case descriptions
- Even if brief, must have meaningful health content"""
        
        try:
            contents = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=prompt)],
                ),
            ]
            
            config = types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=200,
            )
            
            response = self.client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=contents,
                config=config,
            )
            
            # Parse response
            import json
            response_text = response.text.strip()
            
            # Clean markdown
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            
            return {
                "is_valid": result.get("is_legitimate", False),
                "reason": result.get("reason", "Validation failed"),
                "confidence": result.get("confidence", 0.5)
            }
            
        except Exception as e:
            print(f"Validation error: {e}")
            # On error, allow through (fail open)
            return {
                "is_valid": True,
                "reason": "Validation check failed, allowing through",
                "confidence": 0.0
            }


def get_validation_engine() -> ValidationEngine:
    """Get ValidationEngine instance"""
    return ValidationEngine()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Input Validation Engine Test")
    print("=" * 60)
    print()
    
    engine = ValidationEngine()
    
    test_cases = [
        {
            "title": "Test 1: Valid news article",
            "text": "WHO reports 250 cholera cases in Lagos, Nigeria"
        },
        {
            "title": "Test 2: Valid symptom description",
            "text": "Patient has fever and vomiting for 3 days"
        },
        {
            "title": "Test 3: Gibberish with disease name",
            "text": "sjodoksncksndkcdenguexyz"
        },
        {
            "title": "Test 4: Random text",
            "text": "asdfghjkl qwertyuiop zxcvbnm"
        },
        {
            "title": "Test 5: Single word",
            "text": "dengue"
        },
        {
            "title": "Test 6: Test string",
            "text": "test test test"
        }
    ]
    
    for test in test_cases:
        print(f"\n{test['title']}")
        print("-" * 50)
        print(f"Input: {test['text']}")
        
        result = engine.validate_input(test['text'], test['title'])
        
        status = "✓ VALID" if result['is_valid'] else "✗ INVALID"
        print(f"\nResult: {status}")
        print(f"Reason: {result['reason']}")
        print(f"Confidence: {result['confidence']:.2f}")
    
    print()
    print("=" * 60)
    print("Test Complete")
    print("=" * 60)
