import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

// English translations
const en = {
    common: {
        loading: 'Loading...',
        error: 'An error occurred',
        retry: 'Retry',
        cancel: 'Cancel',
        save: 'Save',
        delete: 'Delete',
        edit: 'Edit',
        search: 'Search',
        back: 'Back',
        next: 'Next',
        skip: 'Skip',
        done: 'Done',
        yes: 'Yes',
        no: 'No',
        ok: 'OK',
    },
    auth: {
        login: 'Login',
        logout: 'Logout',
        register: 'Create Account',
        email: 'Email',
        password: 'Password',
        confirmPassword: 'Confirm Password',
        name: 'Full Name',
        forgotPassword: 'Forgot Password?',
        resetPassword: 'Reset Password',
        noAccount: "Don't have an account?",
        hasAccount: 'Already have an account?',
        termsAccept: 'I accept the Terms of Service and Privacy Policy',
        loginError: 'Invalid email or password',
        registerError: 'Could not create account',
    },
    nav: {
        map: 'Map',
        trips: 'Trips',
        alerts: 'Alerts',
        guide: 'Guide',
        profile: 'Profile',
    },
    map: {
        safetyScore: 'Safety Score',
        currentLocation: 'Current Location',
        incidents: 'Incidents',
        filterIncidents: 'Filter Incidents',
        safeZone: 'Safe Zone',
        cautionZone: 'Caution Zone',
        riskZone: 'Risk Zone',
        highRiskZone: 'High Risk Zone',
        safetyScan: 'Safety Scan',
        shareLocation: 'Share Location',
        sos: 'SOS',
    },
    alerts: {
        title: 'Alerts',
        active: 'Active',
        history: 'History',
        noAlerts: 'No active alerts',
        markRead: 'Mark as Read',
        critical: 'Critical',
        high: 'High',
        moderate: 'Moderate',
        low: 'Low',
    },
    cultural: {
        title: 'Cultural Guide',
        topics: 'Topics',
        search: 'Ask a question...',
        emergencyPhrases: 'Emergency Phrases',
        briefing: 'Trip Briefing',
        commonMistakes: 'Common Mistakes',
    },
    trips: {
        title: 'My Trips',
        newTrip: 'New Trip',
        upcoming: 'Upcoming',
        active: 'Active',
        completed: 'Completed',
        destination: 'Destination',
        dates: 'Travel Dates',
        noTrips: 'No trips planned',
    },
    onboarding: {
        welcome: 'Welcome to TravelSafe',
        valueProposition: 'Your AI-powered travel safety companion',
        locationTitle: 'Enable Location',
        locationDescription: 'We use your location to provide real-time safety alerts and nearby emergency services.',
        notificationTitle: 'Stay Informed',
        notificationDescription: 'Get instant alerts about safety situations in your area.',
        profileTitle: 'Tell Us About You',
        experienceQuestion: "What's your travel experience?",
        tourTitle: 'Quick Tour',
        getStarted: 'Get Started',
    },
    errors: {
        network: 'Network error. Please check your connection.',
        generic: 'Something went wrong.',
        notFound: 'Not found',
        unauthorized: 'Please log in to continue',
        offline: 'You are offline. Some features may be unavailable.',
    },
};

// Arabic translations (for Middle East countries)
const ar = {
    common: {
        loading: 'جاري التحميل...',
        error: 'حدث خطأ',
        retry: 'إعادة المحاولة',
        cancel: 'إلغاء',
        save: 'حفظ',
        search: 'بحث',
        back: 'رجوع',
        next: 'التالي',
    },
    nav: {
        map: 'الخريطة',
        trips: 'الرحلات',
        alerts: 'التنبيهات',
        guide: 'الدليل',
        profile: 'الملف الشخصي',
    },
};

i18n
    .use(initReactI18next)
    .init({
        resources: {
            en: { translation: en },
            ar: { translation: ar },
        },
        lng: 'en',
        fallbackLng: 'en',
        interpolation: {
            escapeValue: false,
        },
    });

export default i18n;
