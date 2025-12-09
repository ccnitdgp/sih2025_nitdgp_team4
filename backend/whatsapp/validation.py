"""
Input validation for WhatsApp bot conversation steps.
"""

import re
from typing import Tuple, Optional


class ValidationError(Exception):
  """Custom exception for validation errors."""
  pass


class InputValidator:
  """Validates user inputs at each conversation step."""

  @staticmethod
  def validate_name(name: str) -> Tuple[bool, Optional[str]]:
    """
    Validate user name.
    Rules: Min 2 chars, only letters and spaces allowed.
    """
    if not name or len(name.strip()) < 2:
      return False, "Name must be at least 2 characters long."

    # Allow letters from multiple scripts (Latin, Malayalam, Hindi, etc.) and spaces
    if not re.match(r"^[a-zA-Z\u0900-\u097F\u0D00-\u0D7F\s]+$", name.strip()):
      return False, "Name should contain only letters and spaces."

    if len(name.strip()) > 100:
      return False, "Name is too long. Maximum 100 characters."

    return True, None

  @staticmethod
  def validate_abha_id(abha_id: str) -> Tuple[bool, Optional[str]]:
    """
    Validate ABHA ID format.
    Format: ABHA-XXXX-XXXX (uppercase) or 14 digit number
    This is optional, so empty string is valid.
    """
    if not abha_id or abha_id.strip() == "":
      return True, None  # Optional field

    abha_clean = abha_id.strip()

    # Check format: ABHA-XXXX-XXXX (must be uppercase)
    if re.match(r"^ABHA-\d{4}-\d{4}$", abha_clean):
      return True, None

    # Check 14-digit format
    if re.match(r"^\d{14}$", abha_clean):
      return True, None

    return False, "ABHA ID should be in format ABHA-XXXX-XXXX or 14 digits."

  @staticmethod
  def validate_athidhi_id(athidhi_id: str) -> Tuple[bool, Optional[str]]:
    """
    Validate Athidhi ID.
    This is optional, so empty string is valid.
    Basic format check: alphanumeric, reasonable length.
    """
    if not athidhi_id or athidhi_id.strip() == "":
      return True, None  # Optional field

    athidhi_clean = athidhi_id.strip()

    if len(athidhi_clean) < 5:
      return False, "Athidhi ID seems too short."

    if len(athidhi_clean) > 50:
      return False, "Athidhi ID is too long."

    # Allow alphanumeric and common separators
    if not re.match(r"^[A-Za-z0-9\-_]+$", athidhi_clean):
      return False, "Athidhi ID should contain only letters, numbers, and hyphens."

    return True, None

  @staticmethod
  def validate_location(location: str) -> Tuple[bool, Optional[str]]:
    """
    Validate location input.
    Rules: Not empty, reasonable length.
    """
    if not location or len(location.strip()) < 2:
      return False, "Please enter a valid location."

    if len(location.strip()) > 255:
      return False, "Location name is too long. Maximum 255 characters."

    return True, None

  @staticmethod
  def validate_work_type(work_type: str) -> Tuple[bool, Optional[str]]:
    """
    Validate work type selection.
    """
    valid_types = ["construction", "factory", "housekeeping", "agriculture", "other"]
    if work_type.lower() not in valid_types:
      return False, f"Invalid work type. Must be one of: {', '.join(valid_types)}"

    return True, None

  @staticmethod
  def validate_health_status(health_status: str) -> Tuple[bool, Optional[str]]:
    """
    Validate health status selection.
    """
    valid_statuses = ["healthy", "minor_issues", "serious_issue"]
    if health_status.lower() not in valid_statuses:
      return False, f"Invalid health status. Must be one of: {', '.join(valid_statuses)}"

    return True, None

  @staticmethod
  def validate_language(language: str) -> Tuple[bool, Optional[str]]:
    """
    Validate language selection.
    """
    valid_languages = ["en", "ml", "hi", "ta", "te", "kn"]
    if language.lower() not in valid_languages:
      return False, "Invalid language selection."

    return True, None

  @staticmethod
  def sanitize_input(text: str) -> str:
    """
    Sanitize user input to prevent injection attacks.
    """
    if not text:
      return ""

    # Remove any potential script tags or HTML
    sanitized = re.sub(r"<[^>]*>", "", text)

    # Remove control characters except newlines and tabs
    sanitized = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", sanitized)

    return sanitized.strip()

