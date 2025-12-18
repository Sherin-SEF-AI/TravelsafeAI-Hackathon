import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, X, Check, MapPin, Users, Phone } from 'lucide-react';
import { useLocation } from '../../context/LocationContext';
import './Emergency.css';

interface SOSState {
    id: string | null;
    status: 'idle' | 'countdown' | 'confirmed' | 'cancelled';
    countdown: number;
    result: SOSResult | null;
}

interface SOSResult {
    location_share_url?: string;
    contacts_notified: number;
    emergency_numbers: {
        police: string;
        ambulance: string;
        general: string;
    };
}

const COUNTDOWN_SECONDS = 5;

export function SOSActivation() {
    const navigate = useNavigate();
    const { location: userLocation } = useLocation();

    const [state, setState] = useState<SOSState>({
        id: null,
        status: 'idle',
        countdown: COUNTDOWN_SECONDS,
        result: null,
    });

    // Start countdown when component mounts (SOS was triggered)
    useEffect(() => {
        initiateSOS();
    }, []);

    // Countdown timer
    useEffect(() => {
        if (state.status !== 'countdown' || state.countdown <= 0) return;

        const timer = setInterval(() => {
            setState(prev => {
                if (prev.countdown <= 1) {
                    // Auto-confirm when countdown reaches 0
                    confirmSOS();
                    return { ...prev, countdown: 0 };
                }
                return { ...prev, countdown: prev.countdown - 1 };
            });
        }, 1000);

        return () => clearInterval(timer);
    }, [state.status, state.countdown]);

    const initiateSOS = async () => {
        const lat = userLocation?.lat || 48.8566;
        const lng = userLocation?.lng || 2.3522;

        try {
            const res = await fetch(`/api/v1/emergency/sos/initiate?user_id=demo-user`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    latitude: lat,
                    longitude: lng,
                    country_code: 'FR'
                })
            });

            if (res.ok) {
                const data = await res.json();
                setState(prev => ({
                    ...prev,
                    id: data.sos_id,
                    status: 'countdown',
                    countdown: COUNTDOWN_SECONDS,
                }));
            } else {
                // Fallback to local countdown if API fails
                setState(prev => ({
                    ...prev,
                    id: 'local-' + Date.now(),
                    status: 'countdown',
                    countdown: COUNTDOWN_SECONDS,
                }));
            }
        } catch (e) {
            // Fallback
            setState(prev => ({
                ...prev,
                id: 'local-' + Date.now(),
                status: 'countdown',
                countdown: COUNTDOWN_SECONDS,
            }));
        }
    };

    const confirmSOS = async () => {
        if (!state.id) return;

        setState(prev => ({ ...prev, status: 'confirmed' }));

        try {
            const res = await fetch(`/api/v1/emergency/sos/${state.id}/confirm`, {
                method: 'POST'
            });

            if (res.ok) {
                const data = await res.json();
                setState(prev => ({
                    ...prev,
                    result: {
                        location_share_url: data.location_share_url,
                        contacts_notified: data.actions_taken?.contacts_notified || 0,
                        emergency_numbers: data.emergency_numbers || { police: '911', ambulance: '911', general: '911' }
                    }
                }));
            } else {
                // Use fallback data
                setState(prev => ({
                    ...prev,
                    result: {
                        contacts_notified: 0,
                        emergency_numbers: { police: '911', ambulance: '911', general: '911' }
                    }
                }));
            }
        } catch (e) {
            setState(prev => ({
                ...prev,
                result: {
                    contacts_notified: 0,
                    emergency_numbers: { police: '911', ambulance: '911', general: '911' }
                }
            }));
        }
    };

    const cancelSOS = async () => {
        setState(prev => ({ ...prev, status: 'cancelled' }));

        if (state.id && !state.id.startsWith('local-')) {
            try {
                await fetch(`/api/v1/emergency/sos/${state.id}/cancel`, { method: 'POST' });
            } catch (e) {
                console.error('Failed to cancel SOS:', e);
            }
        }

        // Return to emergency mode after brief delay
        setTimeout(() => navigate('/emergency'), 1000);
    };

    const handleCallEmergency = (number: string) => {
        window.location.href = `tel:${number}`;
    };

    // Countdown UI
    if (state.status === 'countdown') {
        return (
            <div className="sos-activation countdown-mode">
                <div className="countdown-container">
                    <div className="countdown-circle">
                        <span className="countdown-number">{state.countdown}</span>
                    </div>
                    <h1>Sending SOS</h1>
                    <p>Emergency contacts will be notified</p>

                    <button className="cancel-sos-button" onClick={cancelSOS}>
                        <X size={24} />
                        Cancel
                    </button>

                    <div className="sos-warning">
                        <AlertTriangle size={20} />
                        <span>Press cancel if this was accidental</span>
                    </div>
                </div>
            </div>
        );
    }

    // Cancelled UI
    if (state.status === 'cancelled') {
        return (
            <div className="sos-activation cancelled-mode">
                <div className="status-container">
                    <div className="status-icon cancelled">
                        <X size={48} />
                    </div>
                    <h1>SOS Cancelled</h1>
                    <p>No contacts were notified</p>
                </div>
            </div>
        );
    }

    // Confirmed UI
    return (
        <div className="sos-activation confirmed-mode">
            <div className="confirmed-container">
                <div className="status-icon confirmed">
                    <Check size={48} />
                </div>
                <h1>SOS Activated</h1>

                {/* Actions summary */}
                <div className="sos-actions-summary">
                    <div className="summary-item">
                        <Users size={20} />
                        <span>{state.result?.contacts_notified || 0} contacts notified</span>
                    </div>
                    <div className="summary-item">
                        <MapPin size={20} />
                        <span>Location shared</span>
                    </div>
                </div>

                {/* Emergency numbers */}
                <div className="emergency-call-section">
                    <h2>Call for Help</h2>

                    <button
                        className="call-emergency-button"
                        onClick={() => handleCallEmergency(state.result?.emergency_numbers.general || '911')}
                    >
                        <Phone size={24} />
                        <div>
                            <span className="call-label">Emergency</span>
                            <span className="call-number">{state.result?.emergency_numbers.general || '911'}</span>
                        </div>
                    </button>

                    <div className="secondary-numbers">
                        <button onClick={() => handleCallEmergency(state.result?.emergency_numbers.police || '911')}>
                            Police: {state.result?.emergency_numbers.police || '911'}
                        </button>
                        <button onClick={() => handleCallEmergency(state.result?.emergency_numbers.ambulance || '911')}>
                            Ambulance: {state.result?.emergency_numbers.ambulance || '911'}
                        </button>
                    </div>
                </div>

                {/* Share URL */}
                {state.result?.location_share_url && (
                    <div className="share-url-section">
                        <p>Your contacts can track your location at:</p>
                        <code>{state.result.location_share_url}</code>
                    </div>
                )}

                {/* Resolve button */}
                <button className="resolve-sos-button" onClick={() => navigate('/emergency')}>
                    I'm Safe - Close SOS
                </button>
            </div>
        </div>
    );
}
