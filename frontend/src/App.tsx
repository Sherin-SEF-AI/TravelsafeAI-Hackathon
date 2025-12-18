import { useState } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import { Login } from './pages/auth/Login';
import { Register } from './pages/auth/Register';
import { Onboarding } from './pages/onboarding/Onboarding';
import { MainLayout } from './components/layout/MainLayout';
import { ErrorBoundary } from './components/ErrorBoundary';
import { SafetyMap } from './components/map/SafetyMap';
import TripPlanner from './pages/TripPlanner';
import Cultural from './pages/Cultural';
import AlertsPage from './pages/AlertsPage';
import ProfilePage from './pages/ProfilePage';
import { TravelDashboard } from './pages/dashboard';
import {
  EmergencyMode,
  SOSActivation,
  EmergencyContacts,
  SafetyCheckIn,
  EmergencyPhrases
} from './pages/emergency';
import { SafetyChat, SafetySentinel, GuardianConsole, SafetySimulator } from './pages/ai';
import { OfflineDataPage } from './pages/settings';
import {
  VisaChecker,
  DocumentAssistant,
  DigitalNomadVisas,
  EmbassyFinder,
  TranslationHelper
} from './pages/visa';
import { VoiceHotline } from './pages/emergency/VoiceHotline';
import { ScamDatabase } from './pages/safety/ScamDatabase';
import { GeofenceAlerts } from './pages/safety/GeofenceAlerts';
import { FeaturesHub } from './pages/FeaturesHub';
import './App.css';


function App() {
  const { isAuthenticated, isLoading } = useAuth();
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login');
  const [onboardingComplete, setOnboardingComplete] = useState(() => {
    return localStorage.getItem('travelsafe_onboarding_complete') === 'true';
  });

  // Show loading state
  if (isLoading) {
    return (
      <div className="loading-screen">
        <div className="loading-logo">🛡️</div>
        <div className="loading-spinner-large" />
        <p>Loading TravelSafe...</p>
      </div>
    );
  }

  // Auth flow
  if (!isAuthenticated) {
    return (
      <ErrorBoundary>
        {authMode === 'login' ? (
          <Login
            onSwitchToRegister={() => setAuthMode('register')}
            onForgotPassword={() => console.log('Forgot password')}
          />
        ) : (
          <Register onSwitchToLogin={() => setAuthMode('login')} />
        )}
      </ErrorBoundary>
    );
  }

  // Onboarding flow
  if (!onboardingComplete) {
    return (
      <ErrorBoundary>
        <Onboarding onComplete={() => setOnboardingComplete(true)} />
      </ErrorBoundary>
    );
  }

  // Main app
  return (
    <ErrorBoundary>
      <Routes>
        {/* Main tabs with bottom nav */}
        <Route path="/" element={<MainLayout />}>
          <Route index element={<SafetyMap />} />
          <Route path="trips" element={<TripPlanner />} />
          <Route path="features" element={<FeaturesHub />} />
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="guide" element={<Cultural />} />
          <Route path="profile" element={<ProfilePage />} />
        </Route>

        {/* Emergency pages (full screen, no bottom nav) */}
        <Route path="/emergency" element={<EmergencyMode />} />
        <Route path="/emergency/sos" element={<SOSActivation />} />
        <Route path="/emergency/contacts" element={<EmergencyContacts />} />
        <Route path="/emergency/checkin" element={<SafetyCheckIn />} />
        <Route path="/emergency/phrases" element={<EmergencyPhrases />} />
        <Route path="/emergency/hotline" element={<VoiceHotline />} />

        {/* Safety Features */}
        <Route path="/safety/scams" element={<ScamDatabase />} />
        <Route path="/safety/geofence" element={<GeofenceAlerts />} />

        {/* AI Chat & Vision */}
        <Route path="/ai/chat" element={<SafetyChat />} />
        <Route path="/ai/vision" element={<SafetySentinel />} />
        <Route path="/ai/guardian" element={<GuardianConsole />} />
        <Route path="/ai/simulator" element={<SafetySimulator />} />

        {/* Visa & Immigration (VisaVerse Features) */}
        <Route path="/visa" element={<VisaChecker />} />
        <Route path="/visa/check" element={<VisaChecker />} />
        <Route path="/visa/documents" element={<DocumentAssistant />} />
        <Route path="/visa/digital-nomad" element={<DigitalNomadVisas />} />
        <Route path="/visa/embassies" element={<EmbassyFinder />} />
        <Route path="/visa/translate" element={<TranslationHelper />} />

        {/* Travel Dashboard (External APIs) */}
        <Route path="/dashboard" element={<TravelDashboard />} />

        {/* Settings */}
        <Route path="/settings/offline" element={<OfflineDataPage />} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ErrorBoundary>
  );
}

export default App;
