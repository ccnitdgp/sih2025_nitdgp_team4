"""
Conversation flow controller - orchestrates the registration state machine.
"""

from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

try:
  from ..whatsapp_models import (
    WhatsAppSession,
    ConversationStep,
    SessionStatus
  )
  from .session_manager import SessionManager
  from .message_builder import MessageBuilder
  from .message_sender import message_sender
  from .validation import InputValidator
  from .i18n import i18n_service
  from .config import whatsapp_config
except ImportError:
  import sys
  import os
  sys.path.append(os.path.dirname(os.path.dirname(__file__)))
  from whatsapp_models import (
    WhatsAppSession,
    ConversationStep,
    SessionStatus
  )
  from whatsapp.session_manager import SessionManager
  from whatsapp.message_builder import MessageBuilder
  from whatsapp.message_sender import message_sender
  from whatsapp.validation import InputValidator
  from whatsapp.i18n import i18n_service
  from whatsapp.config import whatsapp_config


class ConversationFlowController:
  """Controls the conversation flow and state transitions."""

  def __init__(self, db: Session):
    self.db = db
    self.session_manager = SessionManager(db)
    self.validator = InputValidator()
    self.message_builder = MessageBuilder()

  def handle_message(
    self,
    phone_number: str,
    message_text: Optional[str] = None,
    button_reply_id: Optional[str] = None,
    list_reply_id: Optional[str] = None
  ) -> Tuple[bool, str]:
    """
    Handle incoming message and route to appropriate handler.

    Returns:
      Tuple of (success, response_message)
    """
    # Get or create session
    session = self.session_manager.get_or_create_session(phone_number)

    # Check for special commands
    if message_text:
      command = message_text.lower().strip()
      if command in ["restart", "start over", "reset"]:
        session = self.session_manager.reset_session(phone_number)
        return self._send_language_selector(session)
      elif command == "help":
        return self._send_help_message(session)
      elif command == "status":
        return self._send_registration_status(session)

    # Route based on current step
    current_step = session.current_step

    # Determine user input (button click, list selection, or text)
    user_input = button_reply_id or list_reply_id or message_text

    # Route to step handler
    if current_step == ConversationStep.LANGUAGE_SELECT:
      return self._handle_language_selection(session, user_input)
    elif current_step == ConversationStep.MAIN_MENU:
      return self._handle_main_menu(session, user_input)
    elif current_step == ConversationStep.NAME_INPUT:
      return self._handle_name_input(session, user_input)
    elif current_step == ConversationStep.ABHA_ID:
      return self._handle_abha_id_input(session, user_input)
    elif current_step == ConversationStep.WORK_TYPE:
      return self._handle_work_type_selection(session, user_input)
    elif current_step == ConversationStep.HEALTH_STATUS:
      return self._handle_health_status_selection(session, user_input)
    elif current_step == ConversationStep.LOCATION_CURRENT:
      return self._handle_current_location_input(session, user_input)
    elif current_step == ConversationStep.LOCATION_NATIVE:
      return self._handle_native_location_input(session, user_input)
    elif current_step == ConversationStep.CONFIRMATION:
      return self._handle_confirmation(session, user_input)
    else:
      return False, "Invalid conversation state. Type 'restart' to begin again."

  def _get_language(self, session: WhatsAppSession) -> str:
    """Get session language or default to English."""
    return session.language_preference or "en"

  def _send_language_selector(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send language selection message."""
    header = i18n_service.get_text("language_select", "en")
    body = i18n_service.get_text("language_select_body", "en")

    payload = self.message_builder.build_language_selector(
      to=session.phone_number,
      header=header,
      body=body
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Language selector sent"
    return False, error or "Failed to send message"

  def _handle_language_selection(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle language selection."""
    if not user_input:
      return self._send_language_selector(session)

    lang = user_input.lower().strip()
    is_valid, error = self.validator.validate_language(lang)

    if not is_valid:
      return self._send_language_selector(session)

    # Update session with language
    session = self.session_manager.update_session(
      session,
      next_step=ConversationStep.MAIN_MENU,
      language=lang
    )

    # Send main menu
    return self._send_main_menu(session)

  def _send_main_menu(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send main menu."""
    lang = self._get_language(session)
    header = i18n_service.get_text("main_menu", lang)
    body = i18n_service.get_text("main_menu_body", lang)

    payload = self.message_builder.build_main_menu(
      to=session.phone_number,
      header=header,
      body=body
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Main menu sent"
    return False, error or "Failed to send message"

  def _handle_main_menu(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle main menu selection."""
    if not user_input:
      return self._send_main_menu(session)

    choice = user_input.lower().strip()

    if choice == "register":
      # Start registration flow
      session = self.session_manager.update_session(
        session,
        next_step=ConversationStep.NAME_INPUT
      )
      return self._send_name_prompt(session)
    elif choice == "status":
      return self._send_registration_status(session)
    elif choice == "help":
      return self._send_help_message(session)
    else:
      return self._send_main_menu(session)

  def _send_name_prompt(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send name input prompt."""
    lang = self._get_language(session)
    text = i18n_service.get_text("name_prompt", lang)

    payload = self.message_builder.build_text_message(
      to=session.phone_number,
      body=text
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Name prompt sent"
    return False, error or "Failed to send message"

  def _handle_name_input(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle name input."""
    if not user_input:
      return self._send_name_prompt(session)

    # Sanitize and validate
    name = self.validator.sanitize_input(user_input)
    is_valid, error = self.validator.validate_name(name)

    if not is_valid:
      # Send error message
      lang = self._get_language(session)
      error_text = i18n_service.get_text("name_error", lang)

      # Check retry count
      if session.retry_count >= whatsapp_config.max_retry_attempts:
        # Too many retries, restart
        session = self.session_manager.reset_session(session.phone_number)
        max_retry_text = i18n_service.get_text("max_retries", lang)
        payload = self.message_builder.build_text_message(
          to=session.phone_number,
          body=max_retry_text
        )
        message_sender.send_message(payload)
        return False, "Max retries exceeded"

      # Increment retry count
      session = self.session_manager.update_session(
        session,
        increment_retry=True
      )

      payload = self.message_builder.build_text_message(
        to=session.phone_number,
        body=error_text
      )
      message_sender.send_message(payload)
      return False, "Invalid name"

    # Valid name, save and move to next step
    session = self.session_manager.update_session(
      session,
      next_step=ConversationStep.ABHA_ID,
      data_update={"name": name}
    )

    return self._send_abha_id_prompt(session)

  def _send_abha_id_prompt(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send ABHA ID input prompt."""
    lang = self._get_language(session)
    text = i18n_service.get_text("abha_id_prompt", lang)

    payload = self.message_builder.build_text_message(
      to=session.phone_number,
      body=text
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "ABHA ID prompt sent"
    return False, error or "Failed to send message"

  def _handle_abha_id_input(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle ABHA ID input."""
    if not user_input:
      return self._send_abha_id_prompt(session)

    # Check for skip
    if user_input.lower().strip() == "skip":
      session = self.session_manager.update_session(
        session,
        next_step=ConversationStep.WORK_TYPE,
        data_update={"abha_id": None}
      )
      return self._send_work_type_selector(session)

    # Validate ABHA ID
    abha_id = self.validator.sanitize_input(user_input)
    is_valid, error = self.validator.validate_abha_id(abha_id)

    if not is_valid:
      lang = self._get_language(session)
      error_text = i18n_service.get_text("abha_id_error", lang)

      if session.retry_count >= whatsapp_config.max_retry_attempts:
        # Skip after max retries
        session = self.session_manager.update_session(
          session,
          next_step=ConversationStep.WORK_TYPE,
          data_update={"abha_id": None}
        )
        return self._send_work_type_selector(session)

      session = self.session_manager.update_session(
        session,
        increment_retry=True
      )

      payload = self.message_builder.build_text_message(
        to=session.phone_number,
        body=error_text
      )
      message_sender.send_message(payload)
      return False, "Invalid ABHA ID"

    # Valid, save and move on
    session = self.session_manager.update_session(
      session,
      next_step=ConversationStep.WORK_TYPE,
      data_update={"abha_id": abha_id}
    )

    return self._send_work_type_selector(session)

  def _send_work_type_selector(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send work type selector."""
    lang = self._get_language(session)
    body = i18n_service.get_text("work_type_body", lang)

    payload = self.message_builder.build_work_type_selector(
      to=session.phone_number,
      body=body,
      language=lang
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Work type selector sent"
    return False, error or "Failed to send message"

  def _handle_work_type_selection(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle work type selection."""
    if not user_input:
      return self._send_work_type_selector(session)

    work_type = user_input.lower().strip()
    is_valid, error = self.validator.validate_work_type(work_type)

    if not is_valid:
      return self._send_work_type_selector(session)

    # Save and move to health status
    session = self.session_manager.update_session(
      session,
      next_step=ConversationStep.HEALTH_STATUS,
      data_update={"work_type": work_type}
    )

    return self._send_health_status_selector(session)

  def _send_health_status_selector(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send health status selector."""
    lang = self._get_language(session)
    body = i18n_service.get_text("health_status_body", lang)

    payload = self.message_builder.build_health_status_selector(
      to=session.phone_number,
      body=body,
      language=lang
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Health status selector sent"
    return False, error or "Failed to send message"

  def _handle_health_status_selection(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle health status selection."""
    if not user_input:
      return self._send_health_status_selector(session)

    health_status = user_input.lower().strip()
    is_valid, error = self.validator.validate_health_status(health_status)

    if not is_valid:
      return self._send_health_status_selector(session)

    # Save and move to location input
    session = self.session_manager.update_session(
      session,
      next_step=ConversationStep.LOCATION_CURRENT,
      data_update={"health_status": health_status}
    )

    return self._send_current_location_prompt(session)

  def _send_current_location_prompt(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send current location prompt."""
    lang = self._get_language(session)
    text = i18n_service.get_text("location_current_prompt", lang)

    payload = self.message_builder.build_text_message(
      to=session.phone_number,
      body=text
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Current location prompt sent"
    return False, error or "Failed to send message"

  def _handle_current_location_input(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle current location input."""
    if not user_input:
      return self._send_current_location_prompt(session)

    location = self.validator.sanitize_input(user_input)
    is_valid, error = self.validator.validate_location(location)

    if not is_valid:
      lang = self._get_language(session)
      error_text = i18n_service.get_text("location_current_error", lang)

      if session.retry_count >= whatsapp_config.max_retry_attempts:
        session = self.session_manager.reset_session(session.phone_number)
        return False, "Max retries exceeded"

      session = self.session_manager.update_session(
        session,
        increment_retry=True
      )

      payload = self.message_builder.build_text_message(
        to=session.phone_number,
        body=error_text
      )
      message_sender.send_message(payload)
      return False, "Invalid location"

    # Save and move to native location
    session = self.session_manager.update_session(
      session,
      next_step=ConversationStep.LOCATION_NATIVE,
      data_update={"current_location_kerala": location}
    )

    return self._send_native_location_prompt(session)

  def _send_native_location_prompt(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send native location prompt."""
    lang = self._get_language(session)
    text = i18n_service.get_text("location_native_prompt", lang)

    payload = self.message_builder.build_text_message(
      to=session.phone_number,
      body=text
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Native location prompt sent"
    return False, error or "Failed to send message"

  def _handle_native_location_input(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle native location input."""
    if not user_input:
      return self._send_native_location_prompt(session)

    location = self.validator.sanitize_input(user_input)
    is_valid, error = self.validator.validate_location(location)

    if not is_valid:
      lang = self._get_language(session)
      error_text = i18n_service.get_text("location_native_error", lang)

      if session.retry_count >= whatsapp_config.max_retry_attempts:
        session = self.session_manager.reset_session(session.phone_number)
        return False, "Max retries exceeded"

      session = self.session_manager.update_session(
        session,
        increment_retry=True
      )

      payload = self.message_builder.build_text_message(
        to=session.phone_number,
        body=error_text
      )
      message_sender.send_message(payload)
      return False, "Invalid location"

    # Save and move to confirmation
    session = self.session_manager.update_session(
      session,
      next_step=ConversationStep.CONFIRMATION,
      data_update={"native_place": location}
    )

    return self._send_confirmation(session)

  def _send_confirmation(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send confirmation message with all collected data."""
    lang = self._get_language(session)
    data = session.conversation_data

    # Format confirmation body
    body = i18n_service.get_text(
      "confirmation_body",
      lang,
      name=data.get("name", ""),
      abha_id=data.get("abha_id", "N/A"),
      athidhi_id=data.get("athidhi_id", "N/A"),
      work_type=data.get("work_type", ""),
      health_status=data.get("health_status", ""),
      current_location=data.get("current_location_kerala", ""),
      native_place=data.get("native_place", "")
    )

    header = i18n_service.get_text("confirmation_header", lang)
    confirm_text = i18n_service.get_text("confirm", lang)
    edit_text = i18n_service.get_text("edit", lang)

    payload = self.message_builder.build_confirmation_message(
      to=session.phone_number,
      header=header,
      body=body,
      confirm_text=confirm_text,
      edit_text=edit_text
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Confirmation sent"
    return False, error or "Failed to send message"

  def _handle_confirmation(
    self,
    session: WhatsAppSession,
    user_input: Optional[str]
  ) -> Tuple[bool, str]:
    """Handle confirmation response."""
    if not user_input:
      return self._send_confirmation(session)

    choice = user_input.lower().strip()

    if choice == "confirm":
      # Create registration
      data = session.conversation_data
      registration = self.session_manager.create_registration(
        session=session,
        phone_number=session.phone_number,
        name=data.get("name", ""),
        work_type=data.get("work_type", ""),
        health_status=data.get("health_status", ""),
        current_location_kerala=data.get("current_location_kerala", ""),
        native_place=data.get("native_place", ""),
        language_preference=session.language_preference or "en",
        abha_id=data.get("abha_id"),
        athidhi_id=data.get("athidhi_id")
      )

      # Complete session
      self.session_manager.complete_session(session)

      # Send success message
      lang = self._get_language(session)
      success_text = i18n_service.get_text("registration_complete", lang)

      payload = self.message_builder.build_text_message(
        to=session.phone_number,
        body=success_text
      )

      message_sender.send_message(payload)
      return True, "Registration completed"

    elif choice == "edit":
      # Restart registration
      session = self.session_manager.reset_session(session.phone_number)
      return self._send_language_selector(session)

    else:
      return self._send_confirmation(session)

  def _send_help_message(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send help message."""
    lang = self._get_language(session)
    text = i18n_service.get_text("help_message", lang)

    payload = self.message_builder.build_text_message(
      to=session.phone_number,
      body=text
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Help message sent"
    return False, error or "Failed to send message"

  def _send_registration_status(self, session: WhatsAppSession) -> Tuple[bool, str]:
    """Send registration status."""
    lang = self._get_language(session)
    registration = self.session_manager.get_registration_by_phone(session.phone_number)

    if registration:
      # Format registration details
      details = f"""
📝 Name: {registration.name}
🆔 ABHA ID: {registration.abha_id or 'N/A'}
💼 Work: {registration.work_type.value}
❤️ Health: {registration.health_status.value}
📍 Current: {registration.current_location_kerala}
🏠 Native: {registration.native_place}
📅 Registered: {registration.registered_at.strftime('%Y-%m-%d')}
"""
      text = i18n_service.get_text("registration_exists", lang, details=details)
    else:
      text = i18n_service.get_text("help_message", lang)

    payload = self.message_builder.build_text_message(
      to=session.phone_number,
      body=text
    )

    success, msg_id, error = message_sender.send_message(payload)
    if success:
      return True, "Status sent"
    return False, error or "Failed to send message"

