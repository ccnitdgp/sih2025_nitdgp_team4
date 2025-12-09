// Multilingual translations for the healthcare app
// Supports: English, Hindi, Bengali, Odia, Assamese, Tamil, Malayalam

export type Language = 'en' | 'hi' | 'bn' | 'or' | 'as' | 'ta' | 'ml';

export interface LanguageOption {
  code: Language;
  name: string;
  nativeName: string;
  flag: string;
}

export const languages: LanguageOption[] = [
  { code: 'en', name: 'English', nativeName: 'English', flag: '🇬🇧' },
  { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', flag: '🇮🇳' },
  { code: 'bn', name: 'Bengali', nativeName: 'বাংলা', flag: '🇧🇩' },
  { code: 'or', name: 'Odia', nativeName: 'ଓଡ଼ିଆ', flag: '🇮🇳' },
  { code: 'as', name: 'Assamese', nativeName: 'অসমীয়া', flag: '🇮🇳' },
  { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்', flag: '🇮🇳' },
  { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം', flag: '🇮🇳' },
];

export const translations: Record<Language, Record<string, string>> = {
  en: {
    // Landing & Navigation
    'app.title': 'Migrant Health Kerala',
    'app.subtitle': 'Your Health, Our Priority',
    'nav.home': 'Home',
    'nav.records': 'My Records',
    'nav.help': 'Help',
    'nav.profile': 'Profile',
    'nav.logout': 'Logout',
    'nav.patients': 'Patients',
    'nav.appointments': 'Appointments',
    'nav.overview': 'Overview',
    'nav.users': 'Users',
    'nav.reports': 'Reports',
    'nav.settings': 'Settings',
    
    // Language Selection
    'lang.select': 'Choose Your Language',
    'lang.tap.audio': 'Tap speaker to hear',
    
    // Roles
    'role.select': 'Who are you?',
    'role.migrant': 'Migrant Worker',
    'role.migrant.desc': 'View your health records',
    'role.doctor': 'Doctor',
    'role.doctor.desc': 'Manage patient records',
    'role.admin': 'Admin',
    'role.admin.desc': 'System overview',
    
    // Common Actions
    'action.next': 'Next',
    'action.back': 'Back',
    'action.save': 'Save',
    'action.cancel': 'Cancel',
    'action.submit': 'Submit',
    'action.login': 'Login',
    'action.signup': 'Sign Up',
    'action.listen': 'Listen',
    'action.speak': 'Speak',
    'action.listenPage': 'Listen to this page',
    'action.add': 'Add',
    'action.edit': 'Edit',
    'action.delete': 'Delete',
    'action.search': 'Search',
    'action.call': 'Video Call',
    
    // Forms
    'form.name': 'Full Name',
    'form.name.hint': 'Enter your full name',
    'form.umid': 'UMID',
    'form.umid.hint': 'Your unique migrant ID',
    'form.phone': 'Phone Number',
    'form.phone.hint': 'Your phone number',
    'form.workType': 'Type of Work',
    'form.workType.hint': 'What work do you do?',
    'form.locationKerala': 'Location in Kerala',
    'form.locationKerala.hint': 'Where do you live in Kerala?',
    'form.nativePlace': 'Native Place',
    'form.nativePlace.hint': 'Your hometown',
    'form.healthStatus': 'Health Status',
    'form.symptoms': 'Health Issues / Symptoms',
    'form.symptoms.hint': 'Describe any health problems',
    'form.password': 'Password',
    'form.password.hint': 'Enter password',
    
    // Health Status Options
    'health.healthy': 'Healthy',
    'health.minor': 'Minor Issues',
    'health.serious': 'Serious Issue',
    
    // Work Types
    'work.construction': 'Construction',
    'work.factory': 'Factory',
    'work.housekeeping': 'Housekeeping',
    'work.agriculture': 'Agriculture',
    'work.driver': 'Driver',
    'work.other': 'Other',
    
    // Doctor Dashboard
    'doctor.patients': 'Your Patients',
    'doctor.addPatient': 'Add New Patient',
    'doctor.searchPatient': 'Search by name or UMID',
    'doctor.noPatients': 'No patients yet',
    'doctor.viewDetails': 'View Details',
    'doctor.addAppointment': 'Add Appointment',
    'doctor.diagnosis': 'Diagnosis',
    'doctor.diagnosis.hint': 'Your findings',
    'doctor.observations': 'Observations',
    'doctor.observations.hint': 'Additional notes',
    'doctor.medicines': 'Prescribed Medicines',
    'doctor.medicines.hint': 'Medicine name, dosage',
    'doctor.followUp': 'Follow-up Date',
    'doctor.labTests': 'Lab Tests Recommended',
    'doctor.flagPatient': 'Flag as Concerning',
    
    // Migrant Dashboard
    'migrant.welcome': 'Welcome',
    'migrant.healthSummary': 'My Health Summary',
    'migrant.listenSummary': 'Listen to Summary',
    'migrant.appointments': 'Doctor Visits',
    'migrant.noAppointments': 'No visits yet',
    'migrant.recommendations': 'Health Tips',
    'migrant.videoCall': 'Talk to Doctor',
    'migrant.selectDoctor': 'Choose a Doctor',
    
    // Admin Dashboard
    'admin.overview': 'System Overview',
    'admin.totalMigrants': 'Total Migrant Workers',
    'admin.totalDoctors': 'Total Doctors',
    'admin.totalVisits': 'Health Records',
    'admin.recentActivity': 'Recent Activity',
    'admin.flags': 'Health Alerts',
    'admin.geofence': 'Location Tracking',
    
    // Alerts & Messages
    'alert.success': 'Success!',
    'alert.error': 'Error',
    'alert.saved': 'Saved successfully',
    'alert.umidGenerated': 'UMID Generated',
    'alert.loginSuccess': 'Login successful',
    'alert.flagRaised': 'Health alert sent to admin',
    'alert.geofenceViolation': 'Patient left designated area',
    
    // Tutorial
    'tutorial.welcome': 'Welcome! Let us show you how to use this app.',
    'tutorial.step1': 'Step 1: Select your language',
    'tutorial.step2': 'Step 2: Choose your role',
    'tutorial.step3': 'Step 3: Login or Sign Up',
    'tutorial.replay': 'Replay Tutorial',
  },
  hi: {
    'app.title': 'प्रवासी स्वास्थ्य केरल',
    'app.subtitle': 'आपका स्वास्थ्य, हमारी प्राथमिकता',
    'nav.home': 'होम',
    'nav.records': 'मेरे रिकॉर्ड',
    'nav.help': 'मदद',
    'nav.profile': 'प्रोफ़ाइल',
    'nav.logout': 'लॉग आउट',
    'lang.select': 'अपनी भाषा चुनें',
    'lang.tap.audio': 'सुनने के लिए टैप करें',
    'role.select': 'आप कौन हैं?',
    'role.migrant': 'प्रवासी कामगार',
    'role.migrant.desc': 'अपने स्वास्थ्य रिकॉर्ड देखें',
    'role.doctor': 'डॉक्टर',
    'role.doctor.desc': 'मरीज़ों का प्रबंधन',
    'role.admin': 'एडमिन',
    'role.admin.desc': 'सिस्टम अवलोकन',
    'action.next': 'आगे',
    'action.back': 'पीछे',
    'action.save': 'सहेजें',
    'action.login': 'लॉग इन',
    'action.listen': 'सुनें',
    'action.speak': 'बोलें',
    'form.name': 'पूरा नाम',
    'form.umid': 'यूएमआईडी',
    'health.healthy': 'स्वस्थ',
    'health.minor': 'मामूली समस्या',
    'health.serious': 'गंभीर समस्या',
    'migrant.welcome': 'स्वागत है',
    'migrant.healthSummary': 'मेरा स्वास्थ्य सारांश',
  },
  bn: {
    'app.title': 'অভিবাসী স্বাস্থ্য কেরালা',
    'app.subtitle': 'আপনার স্বাস্থ্য, আমাদের অগ্রাধিকার',
    'nav.home': 'হোম',
    'nav.records': 'আমার রেকর্ড',
    'nav.help': 'সাহায্য',
    'nav.profile': 'প্রোফাইল',
    'nav.logout': 'লগ আউট',
    'lang.select': 'আপনার ভাষা বেছে নিন',
    'role.select': 'আপনি কে?',
    'role.migrant': 'অভিবাসী শ্রমিক',
    'role.doctor': 'ডাক্তার',
    'role.admin': 'অ্যাডমিন',
    'action.next': 'পরবর্তী',
    'action.back': 'আগে',
    'form.name': 'পুরো নাম',
    'health.healthy': 'সুস্থ',
  },
  or: {
    'app.title': 'ପ୍ରବାସୀ ସ୍ୱାସ୍ଥ୍ୟ କେରଳ',
    'lang.select': 'ଆପଣଙ୍କ ଭାଷା ବାଛନ୍ତୁ',
    'role.select': 'ଆପଣ କିଏ?',
    'role.migrant': 'ପ୍ରବାସୀ ଶ୍ରମିକ',
    'role.doctor': 'ଡାକ୍ତର',
    'action.next': 'ପରବର୍ତ୍ତୀ',
  },
  as: {
    'app.title': 'প্ৰব্ৰজন স্বাস্থ্য কেৰালা',
    'lang.select': 'আপোনাৰ ভাষা বাছক',
    'role.select': 'আপুনি কোন?',
    'role.migrant': 'প্ৰব্ৰজনকাৰী শ্ৰমিক',
    'role.doctor': 'চিকিৎসক',
  },
  ta: {
    'app.title': 'புலம்பெயர் சுகாதாரம் கேரளா',
    'lang.select': 'உங்கள் மொழியை தேர்வு செய்யவும்',
    'role.select': 'நீங்கள் யார்?',
    'role.migrant': 'புலம்பெயர் தொழிலாளர்',
    'role.doctor': 'மருத்துவர்',
    'action.next': 'அடுத்து',
  },
  ml: {
    'app.title': 'കുടിയേറ്റ ആരോഗ്യം കേരളം',
    'app.subtitle': 'നിങ്ങളുടെ ആരോഗ്യം, ഞങ്ങളുടെ മുൻഗണന',
    'lang.select': 'നിങ്ങളുടെ ഭാഷ തിരഞ്ഞെടുക്കുക',
    'role.select': 'നിങ്ങൾ ആരാണ്?',
    'role.migrant': 'കുടിയേറ്റ തൊഴിലാളി',
    'role.doctor': 'ഡോക്ടർ',
    'role.admin': 'അഡ്മിൻ',
    'action.next': 'അടുത്തത്',
    'action.back': 'പിന്നിലേക്ക്',
    'form.name': 'മുഴുവൻ പേര്',
    'health.healthy': 'ആരോഗ്യമുള്ള',
  },
};

export function t(key: string, lang: Language): string {
  return translations[lang]?.[key] || translations['en'][key] || key;
}
