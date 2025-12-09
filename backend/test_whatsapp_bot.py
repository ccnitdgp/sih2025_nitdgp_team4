"""
Test script for WhatsApp bot conversation flows.

This script tests the core functionality without requiring actual WhatsApp API calls.
For full integration testing, you'll need to use the webhook with real messages.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from whatsapp_models import Base, ConversationStep
from whatsapp.session_manager import SessionManager
from whatsapp.conversation_flow import ConversationFlowController
from whatsapp.validation import InputValidator
from whatsapp.i18n import i18n_service


# Create in-memory SQLite database for testing
engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)


def test_session_management():
  """Test session CRUD operations."""
  print("\n=== Testing Session Management ===")

  db = SessionLocal()
  manager = SessionManager(db)

  # Test: Create session
  session = manager.get_or_create_session("919876543210")
  assert session.phone_number == "919876543210"
  assert session.current_step == ConversationStep.LANGUAGE_SELECT
  print("✅ Session creation successful")

  # Test: Update session
  session = manager.update_session(
    session,
    next_step=ConversationStep.NAME_INPUT,
    data_update={"name": "Test User"},
    language="en"
  )
  assert session.current_step == ConversationStep.NAME_INPUT
  assert session.conversation_data["name"] == "Test User"
  assert session.language_preference == "en"
  print("✅ Session update successful")

  # Test: Get existing session
  session2 = manager.get_or_create_session("919876543210")
  assert session2.session_id == session.session_id
  print("✅ Session retrieval successful")

  # Test: Reset session
  session3 = manager.reset_session("919876543210")
  assert session3.current_step == ConversationStep.LANGUAGE_SELECT
  assert session3.session_id != session.session_id
  print("✅ Session reset successful")

  db.close()


def test_input_validation():
  """Test input validation for all fields."""
  print("\n=== Testing Input Validation ===")

  validator = InputValidator()

  # Test name validation
  valid_names = ["John Doe", "രാജേഷ് കുമാർ", "राजेश कुमार", "A B"]
  invalid_names = ["A", "John123", ""]

  for name in valid_names:
    is_valid, error = validator.validate_name(name)
    assert is_valid, f"Expected '{name}' to be valid"
  print("✅ Valid names accepted")

  for name in invalid_names:
    is_valid, error = validator.validate_name(name)
    assert not is_valid, f"Expected '{name}' to be invalid"
  print("✅ Invalid names rejected")

  # Test ABHA ID validation
  valid_abha = ["ABHA-1234-5678", "12345678901234", ""]
  invalid_abha = ["ABHA-123", "123", "abha-1234-5678"]

  for abha in valid_abha:
    is_valid, error = validator.validate_abha_id(abha)
    assert is_valid, f"Expected '{abha}' to be valid"
  print("✅ Valid ABHA IDs accepted")

  for abha in invalid_abha:
    is_valid, error = validator.validate_abha_id(abha)
    assert not is_valid, f"Expected '{abha}' to be invalid"
  print("✅ Invalid ABHA IDs rejected")

  # Test location validation
  valid_locations = ["Thiruvananthapuram", "Kochi, Kerala", "തിരുവനന്തപുരം"]
  invalid_locations = ["", "A"]

  for loc in valid_locations:
    is_valid, error = validator.validate_location(loc)
    assert is_valid, f"Expected '{loc}' to be valid"
  print("✅ Valid locations accepted")

  # Test work type validation
  assert validator.validate_work_type("construction")[0]
  assert validator.validate_work_type("factory")[0]
  assert not validator.validate_work_type("invalid")[0]
  print("✅ Work type validation working")

  # Test health status validation
  assert validator.validate_health_status("healthy")[0]
  assert validator.validate_health_status("minor_issues")[0]
  assert not validator.validate_health_status("invalid")[0]
  print("✅ Health status validation working")


def test_i18n_service():
  """Test internationalization service."""
  print("\n=== Testing I18n Service ===")

  # Test text retrieval
  en_text = i18n_service.get_text("name_prompt", "en")
  assert "name" in en_text.lower()
  print(f"✅ English text: {en_text}")

  ml_text = i18n_service.get_text("name_prompt", "ml")
  assert "പേര്" in ml_text
  print(f"✅ Malayalam text: {ml_text}")

  hi_text = i18n_service.get_text("name_prompt", "hi")
  assert "नाम" in hi_text
  print(f"✅ Hindi text: {hi_text}")

  # Test text with variables
  confirmation_text = i18n_service.get_text(
    "confirmation_body",
    "en",
    name="John Doe",
    abha_id="ABHA-1234-5678",
    athidhi_id="N/A",
    work_type="Construction",
    health_status="Healthy",
    current_location="Kochi",
    native_place="Mumbai"
  )
  assert "John Doe" in confirmation_text
  assert "Kochi" in confirmation_text
  print("✅ Variable interpolation working")

  # Test language support check
  assert i18n_service.is_supported("en")
  assert i18n_service.is_supported("ml")
  assert not i18n_service.is_supported("fr")
  print("✅ Language support check working")


def test_complete_registration_flow():
  """Simulate a complete registration flow."""
  print("\n=== Testing Complete Registration Flow ===")

  db = SessionLocal()
  manager = SessionManager(db)
  phone = "919123456789"

  # Step 1: Language selection
  session = manager.get_or_create_session(phone)
  assert session.current_step == ConversationStep.LANGUAGE_SELECT
  session = manager.update_session(
    session,
    next_step=ConversationStep.MAIN_MENU,
    language="en"
  )
  print("✅ Step 1: Language selected")

  # Step 2: Main menu - select register
  session = manager.update_session(
    session,
    next_step=ConversationStep.NAME_INPUT
  )
  assert session.current_step == ConversationStep.NAME_INPUT
  print("✅ Step 2: Registration started")

  # Step 3: Name input
  session = manager.update_session(
    session,
    next_step=ConversationStep.ABHA_ID,
    data_update={"name": "Test Worker"}
  )
  print("✅ Step 3: Name entered")

  # Step 4: ABHA ID (optional, skip)
  session = manager.update_session(
    session,
    next_step=ConversationStep.WORK_TYPE,
    data_update={"abha_id": None}
  )
  print("✅ Step 4: ABHA ID skipped")

  # Step 5: Work type selection
  session = manager.update_session(
    session,
    next_step=ConversationStep.HEALTH_STATUS,
    data_update={"work_type": "construction"}
  )
  print("✅ Step 5: Work type selected")

  # Step 6: Health status
  session = manager.update_session(
    session,
    next_step=ConversationStep.LOCATION_CURRENT,
    data_update={"health_status": "healthy"}
  )
  print("✅ Step 6: Health status selected")

  # Step 7: Current location
  session = manager.update_session(
    session,
    next_step=ConversationStep.LOCATION_NATIVE,
    data_update={"current_location_kerala": "Thiruvananthapuram"}
  )
  print("✅ Step 7: Current location entered")

  # Step 8: Native place
  session = manager.update_session(
    session,
    next_step=ConversationStep.CONFIRMATION,
    data_update={"native_place": "West Bengal"}
  )
  print("✅ Step 8: Native place entered")

  # Step 9: Confirmation
  assert session.current_step == ConversationStep.CONFIRMATION
  data = session.conversation_data
  assert data["name"] == "Test Worker"
  assert data["work_type"] == "construction"
  assert data["health_status"] == "healthy"
  assert data["current_location_kerala"] == "Thiruvananthapuram"
  assert data["native_place"] == "West Bengal"
  print("✅ Step 9: Confirmation data verified")

  # Step 10: Create registration
  registration = manager.create_registration(
    session=session,
    phone_number=phone,
    name=data["name"],
    work_type=data["work_type"],
    health_status=data["health_status"],
    current_location_kerala=data["current_location_kerala"],
    native_place=data["native_place"],
    language_preference="en",
    abha_id=data.get("abha_id")
  )

  assert registration.phone_number == phone
  assert registration.name == "Test Worker"
  print("✅ Step 10: Registration created")

  # Complete session
  session = manager.complete_session(session)
  assert session.current_step == ConversationStep.COMPLETED
  print("✅ Step 11: Session completed")

  # Verify registration can be retrieved
  reg = manager.get_registration_by_phone(phone)
  assert reg is not None
  assert reg.name == "Test Worker"
  print("✅ Step 12: Registration retrieved successfully")

  db.close()


def test_error_handling():
  """Test error handling and retry logic."""
  print("\n=== Testing Error Handling ===")

  db = SessionLocal()
  manager = SessionManager(db)
  phone = "919000000001"

  session = manager.get_or_create_session(phone)
  session = manager.update_session(
    session,
    next_step=ConversationStep.NAME_INPUT,
    language="en"
  )

  # Simulate multiple invalid attempts
  for i in range(3):
    session = manager.update_session(session, increment_retry=True)
    print(f"✅ Retry count incremented: {session.retry_count}")

  assert session.retry_count == 3
  print("✅ Retry limit reached")

  db.close()


def run_all_tests():
  """Run all tests."""
  print("\n" + "="*60)
  print("WhatsApp Bot - Test Suite")
  print("="*60)

  try:
    test_session_management()
    test_input_validation()
    test_i18n_service()
    test_complete_registration_flow()
    test_error_handling()

    print("\n" + "="*60)
    print("✅ All tests passed successfully!")
    print("="*60 + "\n")

  except AssertionError as e:
    print(f"\n❌ Test failed: {str(e)}")
    sys.exit(1)
  except Exception as e:
    print(f"\n❌ Unexpected error: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)


if __name__ == "__main__":
  run_all_tests()


