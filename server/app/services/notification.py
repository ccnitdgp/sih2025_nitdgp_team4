"""
Notification Service - Handles WhatsApp and other notifications.
Integrates with WhatsApp Cloud API for sending messages to migrants, admins, and organisations.
Supports multilingual messages (Malayalam for Admins, Marathi for Org Users, Hindi for Migrants).
"""

import logging
import requests
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime
from uuid import UUID
from sqlalchemy.orm import Session

from app.config import settings
from app.models.migrant import Migrant
from app.models.user import User, UserRole
from app.models.organisation import Organisation
from app.models.district import District

logger = logging.getLogger(__name__)


# =============================================================================
# MULTILINGUAL MESSAGE TEMPLATES
# =============================================================================

class MessageTemplates:
    """Multilingual message templates for notifications."""
    
    # Registration Confirmation
    REGISTRATION = {
        "hindi": (
            "🏥 *UMID स्वास्थ्य पंजीकरण*\n\n"
            "स्वागत है {name}!\n\n"
            "आपकी UMID स्वास्थ्य ID: *{umid}*\n\n"
            "कृपया इस ID को सुरक्षित रखें। केरल में आपकी सभी स्वास्थ्य सेवाओं के लिए इसका उपयोग होगा।\n\n"
            "किसी भी स्वास्थ्य संबंधी समस्या के लिए अपने निर्धारित स्वास्थ्य केंद्र से संपर्क करें।"
        ),
        "malayalam": (
            "🏥 *UMID ആരോഗ്യ രജിസ്ട്രേഷൻ*\n\n"
            "സ്വാഗതം {name}!\n\n"
            "നിങ്ങളുടെ UMID ആരോഗ്യ ID: *{umid}*\n\n"
            "ദയവായി ഈ ID സുരക്ഷിതമായി സൂക്ഷിക്കുക. കേരളത്തിലെ നിങ്ങളുടെ എല്ലാ ആരോഗ്യ സേവനങ്ങൾക്കും ഇത് ഉപയോഗിക്കും.\n\n"
            "ഏതെങ്കിലും ആരോഗ്യ പ്രശ്നങ്ങൾക്ക് നിങ്ങളുടെ നിയുക്ത ആരോഗ്യ കേന്ദ്രവുമായി ബന്ധപ്പെടുക."
        ),
        "marathi": (
            "🏥 *UMID आरोग्य नोंदणी*\n\n"
            "स्वागत आहे {name}!\n\n"
            "तुमचा UMID आरोग्य ID: *{umid}*\n\n"
            "कृपया हा ID सुरक्षित ठेवा. केरळमधील तुमच्या सर्व आरोग्य सेवांसाठी याचा वापर केला जाईल.\n\n"
            "कोणत्याही आरोग्य समस्यांसाठी तुमच्या नियुक्त आरोग्य केंद्राशी संपर्क साधा."
        ),
    }
    
    # Consultation Summary
    CONSULTATION = {
        "hindi": (
            "🩺 *परामर्श सारांश*\n\n"
            "मरीज: {name}\n"
            "UMID: {umid}\n"
            "डॉक्टर: {doctor}\n\n"
            "निदान: {diagnosis}\n"
            "{follow_up}"
            "\n\nकृपया निर्धारित उपचार का पालन करें। लक्षण बिगड़ने पर हमसे संपर्क करें।"
        ),
        "malayalam": (
            "🩺 *കൺസൾട്ടേഷൻ സംഗ്രഹം*\n\n"
            "രോഗി: {name}\n"
            "UMID: {umid}\n"
            "ഡോക്ടർ: {doctor}\n\n"
            "രോഗനിർണയം: {diagnosis}\n"
            "{follow_up}"
            "\n\nദയവായി നിർദ്ദേശിച്ച ചികിത്സ പിന്തുടരുക. ലക്ഷണങ്ങൾ വഷളായാൽ ഞങ്ങളെ ബന്ധപ്പെടുക."
        ),
        "marathi": (
            "🩺 *सल्लामसलत सारांश*\n\n"
            "रुग्ण: {name}\n"
            "UMID: {umid}\n"
            "डॉक्टर: {doctor}\n\n"
            "निदान: {diagnosis}\n"
            "{follow_up}"
            "\n\nकृपया निर्धारित उपचार पाळा. लक्षणे वाढल्यास आमच्याशी संपर्क साधा."
        ),
    }
    
    # Quarantine Notice
    QUARANTINE = {
        "hindi": (
            "⚠️ *क्वारंटाइन सूचना*\n\n"
            "प्रिय {name},\n\n"
            "*{disease}* के निदान के कारण आपको क्वारंटाइन में रखा गया है।\n\n"
            "📍 आपको अपने पंजीकृत स्थान से {radius} मीटर के भीतर रहना होगा।\n"
            "📅 क्वारंटाइन समाप्ति: {valid_until}\n\n"
            "⚠️ इस क्षेत्र से बाहर जाने पर स्वास्थ्य अधिकारियों को अलर्ट भेजा जाएगा।\n\n"
            "कृपया अपनी और दूसरों की सुरक्षा के लिए सहयोग करें।"
        ),
        "malayalam": (
            "⚠️ *ക്വാറന്റൈൻ അറിയിപ്പ്*\n\n"
            "പ്രിയ {name},\n\n"
            "*{disease}* രോഗനിർണയം കാരണം നിങ്ങളെ ക്വാറന്റൈനിൽ ആക്കിയിരിക്കുന്നു.\n\n"
            "📍 നിങ്ങളുടെ രജിസ്റ്റർ ചെയ്ത സ്ഥലത്തിന് {radius} മീറ്റർ ചുറ്റളവിൽ തുടരണം.\n"
            "📅 ക്വാറന്റൈൻ അവസാനിക്കുന്നത്: {valid_until}\n\n"
            "⚠️ ഈ പ്രദേശത്തിന് പുറത്ത് പോകുന്നത് ആരോഗ്യ അധികാരികൾക്ക് അലർട്ട് അയക്കും.\n\n"
            "നിങ്ങളുടെയും മറ്റുള്ളവരുടെയും സുരക്ഷയ്ക്കായി സഹകരിക്കുക."
        ),
        "marathi": (
            "⚠️ *क्वारंटाइन सूचना*\n\n"
            "प्रिय {name},\n\n"
            "*{disease}* च्या निदानामुळे तुम्हाला क्वारंटाइनमध्ये ठेवले आहे.\n\n"
            "📍 तुम्हाला तुमच्या नोंदणीकृत ठिकाणापासून {radius} मीटरच्या आत राहावे लागेल.\n"
            "📅 क्वारंटाइन समाप्ती: {valid_until}\n\n"
            "⚠️ या क्षेत्राबाहेर गेल्यास आरोग्य अधिकाऱ्यांना अलर्ट पाठवला जाईल.\n\n"
            "कृपया तुमच्या आणि इतरांच्या सुरक्षिततेसाठी सहकार्य करा."
        ),
    }
    
    # Geofence Breach Warning (to Migrant)
    GEOFENCE_BREACH_MIGRANT = {
        "hindi": (
            "🚨 *क्वारंटाइन उल्लंघन चेतावनी*\n\n"
            "प्रिय {name},\n\n"
            "आप अपने क्वारंटाइन क्षेत्र से बाहर निकल गए हैं!\n\n"
            "⚠️ कृपया तुरंत अपने निर्धारित क्षेत्र में वापस आएं।\n\n"
            "यह उल्लंघन स्वास्थ्य अधिकारियों को सूचित कर दिया गया है। "
            "बार-बार उल्लंघन करने पर कानूनी कार्रवाई हो सकती है।\n\n"
            "आपातकाल में अपने स्वास्थ्य प्रदाता से संपर्क करें।"
        ),
        "malayalam": (
            "🚨 *ക്വാറന്റൈൻ ലംഘന മുന്നറിയിപ്പ്*\n\n"
            "പ്രിയ {name},\n\n"
            "നിങ്ങൾ ക്വാറന്റൈൻ മേഖലയ്ക്ക് പുറത്ത് പോയിരിക്കുന്നു!\n\n"
            "⚠️ ദയവായി ഉടൻ നിയുക്ത പ്രദേശത്തേക്ക് മടങ്ങുക.\n\n"
            "ഈ ലംഘനം ആരോഗ്യ അധികാരികളെ അറിയിച്ചിരിക്കുന്നു. "
            "ആവർത്തിച്ചുള്ള ലംഘനങ്ങൾ നിയമ നടപടിക്ക് കാരണമാകും.\n\n"
            "അടിയന്തര സാഹചര്യത്തിൽ നിങ്ങളുടെ ആരോഗ്യ പരിചരണ ദാതാവിനെ ബന്ധപ്പെടുക."
        ),
        "marathi": (
            "🚨 *क्वारंटाइन उल्लंघन इशारा*\n\n"
            "प्रिय {name},\n\n"
            "तुम्ही तुमच्या क्वारंटाइन क्षेत्राच्या बाहेर गेला आहात!\n\n"
            "⚠️ कृपया लगेच तुमच्या नियुक्त क्षेत्रात परत या.\n\n"
            "हे उल्लंघन आरोग्य अधिकाऱ्यांना कळवण्यात आले आहे. "
            "वारंवार उल्लंघन केल्यास कायदेशीर कारवाई होऊ शकते.\n\n"
            "आणीबाणीच्या वेळी तुमच्या आरोग्य सेवा प्रदात्याशी संपर्क साधा."
        ),
    }
    
    # Geofence Breach Alert (to Admin)
    GEOFENCE_BREACH_ADMIN = {
        "malayalam": (
            "🚨 *ക്വാറന്റൈൻ ലംഘനം - {district}*\n\n"
            "രോഗി: {name}\n"
            "UMID: {umid}\n"
            "ഫോൺ: {phone}\n"
            "രോഗം: {disease}\n\n"
            "⚠️ രോഗി ക്വാറന്റൈൻ മേഖലയ്ക്ക് {distance}മീ പുറത്ത് പോയി.\n\n"
            "ഉടൻ നടപടി ആവശ്യമാണ്!"
        ),
        "marathi": (
            "🚨 *क्वारंटाइन उल्लंघन - {district}*\n\n"
            "रुग्ण: {name}\n"
            "UMID: {umid}\n"
            "फोन: {phone}\n"
            "रोग: {disease}\n\n"
            "⚠️ रुग्ण क्वारंटाइन झोनच्या {distance}मी बाहेर गेला.\n\n"
            "त्वरित कारवाई आवश्यक!"
        ),
    }
    
    # Disease Alert (to Admin)
    DISEASE_ALERT = {
        "malayalam": (
            "🚨 *രോഗ മുന്നറിയിപ്പ് - {district}*\n\n"
            "പുതിയ കേസ് കണ്ടെത്തി:\n\n"
            "രോഗം: *{disease}*\n"
            "തീവ്രത: {severity}\n"
            "രോഗി UMID: {umid}\n"
            "രോഗി: {name}\n"
            "ഫോൺ: {phone}\n\n"
            "നടപടി ആവശ്യമാണ്: കേസ് അവലോകനം ചെയ്ത് നിയന്ത്രണ നടപടികൾ ആരംഭിക്കുക."
        ),
        "marathi": (
            "🚨 *रोग इशारा - {district}*\n\n"
            "नवीन केस आढळला:\n\n"
            "रोग: *{disease}*\n"
            "तीव्रता: {severity}\n"
            "रुग्ण UMID: {umid}\n"
            "रुग्ण: {name}\n"
            "फोन: {phone}\n\n"
            "कारवाई आवश्यक: केस तपासा आणि नियंत्रण उपाय सुरू करा."
        ),
    }
    
    # Compliance Violation (to Organisation)
    COMPLIANCE_ORG = {
        "marathi": (
            "⚠️ *ISMWA अनुपालन इशारा*\n\n"
            "संस्था: {org_name}\n\n"
            "एकूण उल्लंघने: {total}\n\n"
            "{summary}\n\n"
            "कृपया आंतरराज्य स्थलांतरित कामगार कायदा, 1979 अंतर्गत दंड टाळण्यासाठी "
            "या समस्या तात्काळ सोडवा.\n\n"
            "मार्गदर्शनासाठी जिल्हा आरोग्य कार्यालयाशी संपर्क साधा."
        ),
        "malayalam": (
            "⚠️ *ISMWA അനുസരണ മുന്നറിയിപ്പ്*\n\n"
            "സ്ഥാപനം: {org_name}\n\n"
            "ആകെ ലംഘനങ്ങൾ: {total}\n\n"
            "{summary}\n\n"
            "ഇന്റർ-സ്റ്റേറ്റ് മൈഗ്രന്റ് വർക്ക്മെൻ ആക്ട്, 1979 പ്രകാരമുള്ള പിഴകൾ ഒഴിവാക്കാൻ "
            "ഈ പ്രശ്നങ്ങൾ ഉടൻ പരിഹരിക്കുക.\n\n"
            "മാർഗനിർദേശത്തിന് ജില്ലാ ആരോഗ്യ ഓഫീസുമായി ബന്ധപ്പെടുക."
        ),
    }
    
    # Compliance Violation (to Admin)
    COMPLIANCE_ADMIN = {
        "malayalam": (
            "⚠️ *ISMWA അനുസരണ ലംഘനം*\n\n"
            "സ്ഥാപനം: {org_name}\n"
            "ബന്ധപ്പെടുക: {contact}\n"
            "ഫോൺ: {phone}\n\n"
            "ലംഘനങ്ങൾ: {total}\n"
            "ഗുരുതരമായവ: {critical}\n\n"
            "അവലോകനം ആവശ്യമാണ്. സ്ഥാപനത്തിന് പിഴ ചുമത്തപ്പെടാം."
        ),
        "marathi": (
            "⚠️ *ISMWA अनुपालन उल्लंघन*\n\n"
            "संस्था: {org_name}\n"
            "संपर्क: {contact}\n"
            "फोन: {phone}\n\n"
            "उल्लंघने: {total}\n"
            "गंभीर: {critical}\n\n"
            "आढावा आवश्यक. संस्थेवर दंड होऊ शकतो."
        ),
    }


class WhatsAppConfig:
    """WhatsApp Cloud API configuration."""
    
    def __init__(self):
        self.phone_number_id = getattr(settings, 'whatsapp_phone_number_id', None)
        self.access_token = getattr(settings, 'whatsapp_access_token', None)
        self.api_version = "v18.0"
        self.base_url = f"https://graph.facebook.com/{self.api_version}"
    
    @property
    def is_configured(self) -> bool:
        return bool(self.phone_number_id and self.access_token)


whatsapp_config = WhatsAppConfig()


class NotificationService:
    """
    Service for sending notifications via WhatsApp and other channels.
    Supports multilingual messages based on recipient role.
    """
    
    def __init__(self):
        self.config = whatsapp_config
        self.templates = MessageTemplates()
        self.max_retries = 3
        self.retry_delay = 2
    
    def _get_language_for_user(self, user: User) -> str:
        """
        Determine the language based on user role.
        - Admins (Kerala): Malayalam
        - Org Users: Marathi
        - Others: Hindi
        """
        if user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
            return "malayalam"
        elif user.role == UserRole.ORG_USER:
            return "marathi"
        return "hindi"
    
    def _get_language_for_migrant(self) -> str:
        """Migrants always receive messages in Hindi."""
        return "hindi"
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers for WhatsApp API requests."""
        return {
            "Authorization": f"Bearer {self.config.access_token}",
            "Content-Type": "application/json"
        }
    
    def _send_whatsapp_message(
        self,
        to: str,
        message: str,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Send a WhatsApp message via Cloud API.
        
        Returns:
            Tuple of (success, message_id, error_message)
        """
        if not self.config.is_configured:
            logger.warning("WhatsApp not configured - message logged but not sent")
            return False, None, "WhatsApp API not configured"
        
        # Format phone number (remove + if present, ensure country code)
        phone = to.replace("+", "").replace(" ", "")
        if not phone.startswith("91") and len(phone) == 10:
            phone = f"91{phone}"
        
        url = f"{self.config.base_url}/{self.config.phone_number_id}/messages"
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": phone,
            "type": "text",
            "text": {"body": message}
        }
        
        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                message_id = data.get("messages", [{}])[0].get("id")
                logger.info(f"WhatsApp message sent to {phone}, ID: {message_id}")
                return True, message_id, None
            else:
                error_data = response.json()
                error_msg = error_data.get("error", {}).get("message", "Unknown error")
                logger.error(f"WhatsApp API error: {error_msg}")
                return False, None, error_msg
                
        except requests.exceptions.Timeout:
            logger.error("WhatsApp API timeout")
            return False, None, "Request timeout"
        except Exception as e:
            logger.error(f"WhatsApp send error: {str(e)}")
            return False, None, str(e)
    
    # =========================================================================
    # HIGH-LEVEL NOTIFICATION METHODS
    # =========================================================================
    
    def notify_migrant_registration(
        self,
        migrant: Migrant,
        umid: str,
    ) -> Tuple[bool, Optional[str]]:
        """
        Send registration confirmation to migrant in Hindi.
        """
        template = self.templates.REGISTRATION["hindi"]
        message = template.format(name=migrant.name, umid=umid)
        
        success, msg_id, error = self._send_whatsapp_message(migrant.phone, message)
        logger.info(f"Registration notification (Hindi) to {migrant.phone}: {'sent' if success else 'failed'}")
        
        return success, msg_id if success else error
    
    def notify_migrant_consultation(
        self,
        migrant: Migrant,
        diagnosis: str,
        doctor_name: str,
        follow_up_date: Optional[datetime] = None,
    ) -> Tuple[bool, Optional[str]]:
        """
        Send consultation summary to migrant in Hindi.
        """
        follow_up = f"\nफॉलो-अप: {follow_up_date.strftime('%d %B %Y')}" if follow_up_date else ""
        
        template = self.templates.CONSULTATION["hindi"]
        message = template.format(
            name=migrant.name,
            umid=migrant.umid,
            doctor=doctor_name,
            diagnosis=diagnosis,
            follow_up=follow_up
        )
        
        success, msg_id, error = self._send_whatsapp_message(migrant.phone, message)
        return success, msg_id if success else error
    
    def notify_migrant_quarantine(
        self,
        migrant: Migrant,
        disease: str,
        geofence_radius: float,
        valid_until: datetime,
    ) -> Tuple[bool, Optional[str]]:
        """
        Notify migrant about quarantine in Hindi.
        """
        template = self.templates.QUARANTINE["hindi"]
        message = template.format(
            name=migrant.name,
            disease=disease,
            radius=int(geofence_radius),
            valid_until=valid_until.strftime('%d %B %Y')
        )
        
        success, msg_id, error = self._send_whatsapp_message(migrant.phone, message)
        return success, msg_id if success else error
    
    def notify_migrant_geofence_breach(
        self,
        migrant: Migrant,
    ) -> Tuple[bool, Optional[str]]:
        """
        Warn migrant about geofence breach in Hindi.
        """
        template = self.templates.GEOFENCE_BREACH_MIGRANT["hindi"]
        message = template.format(name=migrant.name)
        
        success, msg_id, error = self._send_whatsapp_message(migrant.phone, message)
        return success, msg_id if success else error
    
    def notify_admin_disease_alert(
        self,
        db: Session,
        district_id: UUID,
        migrant: Migrant,
        disease: str,
        severity: str,
    ) -> List[Tuple[str, bool]]:
        """
        Notify district admin(s) about disease detection in Malayalam.
        """
        results = []
        
        # Get district info
        district = db.query(District).filter(District.id == district_id).first()
        district_name = district.name if district else "Unknown"
        
        # Get district admins - send in Malayalam
        admins = db.query(User).filter(
            User.district_id == district_id,
            User.role == UserRole.ADMIN,
            User.is_active == True
        ).all()
        
        template = self.templates.DISEASE_ALERT["malayalam"]
        message = template.format(
            district=district_name,
            disease=disease,
            severity=severity,
            umid=migrant.umid,
            name=migrant.name,
            phone=migrant.phone
        )
        
        for admin in admins:
            success, _, _ = self._send_whatsapp_message(admin.phone, message)
            results.append((admin.phone, success))
            logger.info(f"Disease alert (Malayalam) to admin {admin.phone}: {'sent' if success else 'failed'}")
        
        # Also notify super admins in Malayalam
        super_admins = db.query(User).filter(
            User.role == UserRole.SUPER_ADMIN,
            User.is_active == True
        ).all()
        
        for sa in super_admins:
            success, _, _ = self._send_whatsapp_message(sa.phone, message)
            results.append((sa.phone, success))
        
        return results
    
    def notify_admin_geofence_breach(
        self,
        db: Session,
        district_id: UUID,
        migrant: Migrant,
        distance_from_fence: float,
    ) -> List[Tuple[str, bool]]:
        """
        Notify admin(s) about geofence breach in Malayalam.
        """
        results = []
        
        # Get district info
        district = db.query(District).filter(District.id == district_id).first()
        district_name = district.name if district else "Unknown"
        
        disease = ', '.join(migrant.current_diseases) if migrant.current_diseases else 'Unknown'
        
        # Get district admins - send in Malayalam
        admins = db.query(User).filter(
            User.district_id == district_id,
            User.role == UserRole.ADMIN,
            User.is_active == True
        ).all()
        
        template = self.templates.GEOFENCE_BREACH_ADMIN["malayalam"]
        message = template.format(
            district=district_name,
            name=migrant.name,
            umid=migrant.umid,
            phone=migrant.phone,
            disease=disease,
            distance=int(distance_from_fence)
        )
        
        for admin in admins:
            success, _, _ = self._send_whatsapp_message(admin.phone, message)
            results.append((admin.phone, success))
            logger.info(f"Geofence breach alert (Malayalam) to admin {admin.phone}")
        
        # Also notify super admins in Malayalam
        super_admins = db.query(User).filter(
            User.role == UserRole.SUPER_ADMIN,
            User.is_active == True
        ).all()
        
        for sa in super_admins:
            success, _, _ = self._send_whatsapp_message(sa.phone, message)
            results.append((sa.phone, success))
        
        return results
    
    def notify_organisation_compliance_violation(
        self,
        org: Organisation,
        violation_summary: str,
        total_violations: int,
    ) -> Tuple[bool, Optional[str]]:
        """
        Notify organisation about compliance violations in Marathi.
        """
        if not org.contact_phone:
            return False, "No contact phone for organisation"
        
        template = self.templates.COMPLIANCE_ORG["marathi"]
        message = template.format(
            org_name=org.name,
            total=total_violations,
            summary=violation_summary
        )
        
        success, msg_id, error = self._send_whatsapp_message(org.contact_phone, message)
        logger.info(f"Compliance alert (Marathi) to org {org.name}: {'sent' if success else 'failed'}")
        return success, msg_id if success else error
    
    def notify_admin_compliance_violation(
        self,
        db: Session,
        district_id: UUID,
        org: Organisation,
        total_violations: int,
        critical_count: int,
    ) -> List[Tuple[str, bool]]:
        """
        Notify admins about organisation compliance violations in Malayalam.
        """
        results = []
        
        # Get district admins - send in Malayalam
        admins = db.query(User).filter(
            User.district_id == district_id,
            User.role == UserRole.ADMIN,
            User.is_active == True
        ).all()
        
        template = self.templates.COMPLIANCE_ADMIN["malayalam"]
        message = template.format(
            org_name=org.name,
            contact=org.contact_person or 'N/A',
            phone=org.contact_phone or 'N/A',
            total=total_violations,
            critical=critical_count
        )
        
        for admin in admins:
            success, _, _ = self._send_whatsapp_message(admin.phone, message)
            results.append((admin.phone, success))
            logger.info(f"Compliance alert (Malayalam) to admin {admin.phone}")
        
        # Also notify super admins for critical violations in Malayalam
        if critical_count > 0:
            super_admins = db.query(User).filter(
                User.role == UserRole.SUPER_ADMIN,
                User.is_active == True
            ).all()
            
            for sa in super_admins:
                success, _, _ = self._send_whatsapp_message(sa.phone, message)
                results.append((sa.phone, success))
        
        return results


# Global instance
notification_service = NotificationService()
