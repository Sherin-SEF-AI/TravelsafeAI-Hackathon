import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { MapPin, ChevronRight, Bell, User, Globe } from 'lucide-react';
import './Onboarding.css';

interface OnboardingProps {
    onComplete: () => void;
}

const slides = [
    {
        id: 'welcome',
        icon: '🛡️',
        iconSize: 80,
    },
    {
        id: 'location',
        icon: <MapPin size={48} />,
        iconColor: '#3b82f6',
        permission: 'location',
    },
    {
        id: 'notifications',
        icon: <Bell size={48} />,
        iconColor: '#f59e0b',
        permission: 'notifications',
    },
    {
        id: 'profile',
        icon: <User size={48} />,
        iconColor: '#22c55e',
        hasInput: true,
    },
    {
        id: 'tour',
        icon: <Globe size={48} />,
        iconColor: '#8b5cf6',
    },
];

export function Onboarding({ onComplete }: OnboardingProps) {
    const { t } = useTranslation();
    const [currentSlide, setCurrentSlide] = useState(0);
    const [travelExperience, setTravelExperience] = useState('intermediate');
    const [permissionGranted, setPermissionGranted] = useState<Record<string, boolean>>({});

    const slide = slides[currentSlide];
    const isLast = currentSlide === slides.length - 1;

    const handleNext = async () => {
        // Handle permission requests
        if (slide.permission === 'location') {
            try {
                const result = await navigator.permissions.query({ name: 'geolocation' });
                if (result.state === 'prompt') {
                    navigator.geolocation.getCurrentPosition(
                        () => setPermissionGranted(prev => ({ ...prev, location: true })),
                        () => setPermissionGranted(prev => ({ ...prev, location: false }))
                    );
                }
            } catch (e) {
                console.log('Location permission check failed');
            }
        }

        if (slide.permission === 'notifications' && 'Notification' in window) {
            const result = await Notification.requestPermission();
            setPermissionGranted(prev => ({ ...prev, notifications: result === 'granted' }));
        }

        if (isLast) {
            localStorage.setItem('travelsafe_onboarding_complete', 'true');
            localStorage.setItem('travelsafe_travel_experience', travelExperience);
            onComplete();
        } else {
            setCurrentSlide(prev => prev + 1);
        }
    };

    const handleSkip = () => {
        localStorage.setItem('travelsafe_onboarding_complete', 'true');
        onComplete();
    };

    const renderSlideContent = () => {
        switch (slide.id) {
            case 'welcome':
                return (
                    <>
                        <span className="onboarding-emoji">{slide.icon}</span>
                        <h1>{t('onboarding.welcome')}</h1>
                        <p className="onboarding-description">{t('onboarding.valueProposition')}</p>
                        <div className="feature-list">
                            <div className="feature-item">
                                <span className="feature-icon">🗺️</span>
                                <span>Real-time safety maps</span>
                            </div>
                            <div className="feature-item">
                                <span className="feature-icon">⚠️</span>
                                <span>Instant safety alerts</span>
                            </div>
                            <div className="feature-item">
                                <span className="feature-icon">🌍</span>
                                <span>Cultural guidance</span>
                            </div>
                            <div className="feature-item">
                                <span className="feature-icon">🆘</span>
                                <span>Emergency assistance</span>
                            </div>
                        </div>
                    </>
                );

            case 'location':
                return (
                    <>
                        <div className="onboarding-icon" style={{ color: slide.iconColor }}>
                            {slide.icon}
                        </div>
                        <h1>{t('onboarding.locationTitle')}</h1>
                        <p className="onboarding-description">{t('onboarding.locationDescription')}</p>
                        {permissionGranted.location !== undefined && (
                            <div className={`permission-status ${permissionGranted.location ? 'granted' : 'denied'}`}>
                                {permissionGranted.location ? '✓ Location enabled' : 'Location access denied'}
                            </div>
                        )}
                    </>
                );

            case 'notifications':
                return (
                    <>
                        <div className="onboarding-icon" style={{ color: slide.iconColor }}>
                            {slide.icon}
                        </div>
                        <h1>{t('onboarding.notificationTitle')}</h1>
                        <p className="onboarding-description">{t('onboarding.notificationDescription')}</p>
                    </>
                );

            case 'profile':
                return (
                    <>
                        <div className="onboarding-icon" style={{ color: slide.iconColor }}>
                            {slide.icon}
                        </div>
                        <h1>{t('onboarding.profileTitle')}</h1>
                        <p className="onboarding-description">{t('onboarding.experienceQuestion')}</p>
                        <div className="experience-options">
                            {['beginner', 'intermediate', 'experienced'].map(level => (
                                <button
                                    key={level}
                                    className={`experience-option ${travelExperience === level ? 'active' : ''}`}
                                    onClick={() => setTravelExperience(level)}
                                >
                                    <span className="experience-emoji">
                                        {level === 'beginner' ? '🌱' : level === 'intermediate' ? '✈️' : '🌍'}
                                    </span>
                                    <span className="experience-label">{level.charAt(0).toUpperCase() + level.slice(1)}</span>
                                </button>
                            ))}
                        </div>
                    </>
                );

            case 'tour':
                return (
                    <>
                        <div className="onboarding-icon" style={{ color: slide.iconColor }}>
                            {slide.icon}
                        </div>
                        <h1>{t('onboarding.tourTitle')}</h1>
                        <div className="tour-features">
                            <div className="tour-item">
                                <span className="tour-icon">🗺️</span>
                                <div>
                                    <strong>Safety Map</strong>
                                    <p>Explore safety levels worldwide</p>
                                </div>
                            </div>
                            <div className="tour-item">
                                <span className="tour-icon">✈️</span>
                                <div>
                                    <strong>Trip Planner</strong>
                                    <p>Plan and track your journeys</p>
                                </div>
                            </div>
                            <div className="tour-item">
                                <span className="tour-icon">📚</span>
                                <div>
                                    <strong>Cultural Guide</strong>
                                    <p>Learn local customs</p>
                                </div>
                            </div>
                        </div>
                    </>
                );

            default:
                return null;
        }
    };

    return (
        <div className="onboarding-container">
            <button className="skip-button" onClick={handleSkip}>
                {t('common.skip')}
            </button>

            <div className="onboarding-content">
                {renderSlideContent()}
            </div>

            <div className="onboarding-footer">
                <div className="slide-indicators">
                    {slides.map((_, index) => (
                        <div
                            key={index}
                            className={`indicator ${index === currentSlide ? 'active' : ''} ${index < currentSlide ? 'completed' : ''}`}
                        />
                    ))}
                </div>

                <button className="next-button" onClick={handleNext}>
                    <span>{isLast ? t('onboarding.getStarted') : t('common.next')}</span>
                    <ChevronRight size={20} />
                </button>
            </div>
        </div>
    );
}
