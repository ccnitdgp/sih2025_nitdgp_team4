"""
Message builder for constructing WhatsApp interactive messages.
"""

from typing import Dict, Any, List, Optional


class MessageBuilder:
  """Builds WhatsApp-compatible interactive message payloads."""

  @staticmethod
  def build_text_message(to: str, body: str) -> Dict[str, Any]:
    """Build a simple text message."""
    return {
      "messaging_product": "whatsapp",
      "recipient_type": "individual",
      "to": to,
      "type": "text",
      "text": {
        "body": body
      }
    }

  @staticmethod
  def build_list_message(
    to: str,
    header: str,
    body: str,
    button_text: str,
    sections: List[Dict[str, Any]]
  ) -> Dict[str, Any]:
    """
    Build an interactive list message (up to 10 options).

    Args:
      to: Recipient phone number
      header: Header text
      body: Body text
      button_text: Text for the button that opens the list
      sections: List of sections, each with rows

    Example section:
      {
        "title": "Section Title",
        "rows": [
          {"id": "option1", "title": "Option 1", "description": "Description"}
        ]
      }
    """
    return {
      "messaging_product": "whatsapp",
      "recipient_type": "individual",
      "to": to,
      "type": "interactive",
      "interactive": {
        "type": "list",
        "header": {
          "type": "text",
          "text": header
        },
        "body": {
          "text": body
        },
        "action": {
          "button": button_text,
          "sections": sections
        }
      }
    }

  @staticmethod
  def build_button_message(
    to: str,
    body: str,
    buttons: List[Dict[str, str]],
    header: Optional[str] = None
  ) -> Dict[str, Any]:
    """
    Build an interactive button message (up to 3 buttons).

    Args:
      to: Recipient phone number
      body: Message body text
      buttons: List of buttons, each with id and title
      header: Optional header text

    Example button:
      {"id": "button1", "title": "Button Text"}
    """
    # Format buttons for WhatsApp API
    formatted_buttons = [
      {
        "type": "reply",
        "reply": {
          "id": btn["id"],
          "title": btn["title"]
        }
      }
      for btn in buttons
    ]

    message = {
      "messaging_product": "whatsapp",
      "recipient_type": "individual",
      "to": to,
      "type": "interactive",
      "interactive": {
        "type": "button",
        "body": {
          "text": body
        },
        "action": {
          "buttons": formatted_buttons
        }
      }
    }

    if header:
      message["interactive"]["header"] = {
        "type": "text",
        "text": header
      }

    return message

  @staticmethod
  def build_language_selector(to: str, header: str, body: str) -> Dict[str, Any]:
    """Build language selection list message."""
    sections = [{
      "title": "Languages",
      "rows": [
        {
          "id": "en",
          "title": "English",
          "description": "Select English"
        },
        {
          "id": "ml",
          "title": "മലയാളം",
          "description": "Malayalam"
        },
        {
          "id": "hi",
          "title": "हिंदी",
          "description": "Hindi"
        },
        {
          "id": "ta",
          "title": "தமிழ்",
          "description": "Tamil"
        }
      ]
    }]

    return MessageBuilder.build_list_message(
      to=to,
      header=header,
      body=body,
      button_text="Select Language",
      sections=sections
    )

  @staticmethod
  def build_main_menu(to: str, header: str, body: str) -> Dict[str, Any]:
    """Build main menu list message."""
    sections = [{
      "title": "Options",
      "rows": [
        {
          "id": "register",
          "title": "Register as Worker",
          "description": "Start registration process"
        },
        {
          "id": "status",
          "title": "Check Status",
          "description": "View your registration"
        },
        {
          "id": "help",
          "title": "Help",
          "description": "Get assistance"
        }
      ]
    }]

    return MessageBuilder.build_list_message(
      to=to,
      header=header,
      body=body,
      button_text="Choose Option",
      sections=sections
    )

  @staticmethod
  def build_work_type_selector(to: str, body: str, language: str = "en") -> Dict[str, Any]:
    """Build work type selection list message."""
    # Work type translations
    work_types = {
      "en": {
        "construction": "🏗️ Construction",
        "factory": "🏭 Factory",
        "housekeeping": "🏠 Housekeeping",
        "agriculture": "🌾 Agriculture",
        "other": "📦 Other"
      },
      "ml": {
        "construction": "🏗️ നിർമ്മാണം",
        "factory": "🏭 ഫാക്ടറി",
        "housekeeping": "🏠 ഗൃഹപരിപാലനം",
        "agriculture": "🌾 കൃഷി",
        "other": "📦 മറ്റുള്ളവ"
      },
      "hi": {
        "construction": "🏗️ निर्माण",
        "factory": "🏭 फैक्टरी",
        "housekeeping": "🏠 गृह रखरखाव",
        "agriculture": "🌾 कृषि",
        "other": "📦 अन्य"
      },
      "ta": {
        "construction": "🏗️ கட்டுமானம்",
        "factory": "🏭 தொழிற்சாலை",
        "housekeeping": "🏠 வீட்டு பராமரிப்பு",
        "agriculture": "🌾 விவசாயம்",
        "other": "📦 மற்றவை"
      }
    }

    lang_work_types = work_types.get(language, work_types["en"])

    sections = [{
      "title": "Work Types",
      "rows": [
        {"id": "construction", "title": lang_work_types["construction"]},
        {"id": "factory", "title": lang_work_types["factory"]},
        {"id": "housekeeping", "title": lang_work_types["housekeeping"]},
        {"id": "agriculture", "title": lang_work_types["agriculture"]},
        {"id": "other", "title": lang_work_types["other"]}
      ]
    }]

    return MessageBuilder.build_list_message(
      to=to,
      header="Type of Work",
      body=body,
      button_text="Select Work Type",
      sections=sections
    )

  @staticmethod
  def build_health_status_selector(to: str, body: str, language: str = "en") -> Dict[str, Any]:
    """Build health status selection button message."""
    # Health status translations
    health_statuses = {
      "en": {
        "healthy": "😊 Healthy",
        "minor_issues": "😟 Minor Issues",
        "serious_issue": "🏥 Serious Issue"
      },
      "ml": {
        "healthy": "😊 ആരോഗ്യകരം",
        "minor_issues": "😟 ചെറിയ പ്രശ്നങ്ങൾ",
        "serious_issue": "🏥 ഗുരുതരമായ പ്രശ്നം"
      },
      "hi": {
        "healthy": "😊 स्वस्थ",
        "minor_issues": "😟 छोटी समस्याएं",
        "serious_issue": "🏥 गंभीर समस्या"
      },
      "ta": {
        "healthy": "😊 ஆரோக்கியமானது",
        "minor_issues": "😟 சிறிய பிரச்சினைகள்",
        "serious_issue": "🏥 கடுமையான பிரச்சினை"
      }
    }

    lang_statuses = health_statuses.get(language, health_statuses["en"])

    buttons = [
      {"id": "healthy", "title": lang_statuses["healthy"]},
      {"id": "minor_issues", "title": lang_statuses["minor_issues"]},
      {"id": "serious_issue", "title": lang_statuses["serious_issue"]}
    ]

    return MessageBuilder.build_button_message(
      to=to,
      body=body,
      buttons=buttons
    )

  @staticmethod
  def build_confirmation_message(
    to: str,
    header: str,
    body: str,
    confirm_text: str,
    edit_text: str
  ) -> Dict[str, Any]:
    """Build confirmation message with Confirm/Edit buttons."""
    buttons = [
      {"id": "confirm", "title": confirm_text},
      {"id": "edit", "title": edit_text}
    ]

    return MessageBuilder.build_button_message(
      to=to,
      body=body,
      buttons=buttons,
      header=header
    )


