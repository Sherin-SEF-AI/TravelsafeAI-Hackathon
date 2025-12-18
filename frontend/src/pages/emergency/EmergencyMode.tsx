import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Phone, MapPin, Hospital, Share2, Shield, X, AlertTriangle, PhoneCall } from 'lucide-react';
import { useLocation } from '../../context/LocationContext';
import './Emergency.css';

interface EmergencyNumbers {
    police: string;
    ambulance: string;
    fire: string;
    general: string;
    tourist_police?: string;
}

export function EmergencyMode() {
    const navigate = useNavigate();
    const { location: userLocation } = useLocation();
    const [emergencyNumbers, setEmergencyNumbers] = useState<EmergencyNumbers | null>(null);
    const [countryCode] = useState('US');
    const [nearestHospital, setNearestHospital] = useState<{ name: string; distance: string; address: string } | null>(null);
    const [isSharing, setIsSharing] = useState(false);
    const [shareUrl, setShareUrl] = useState<string | null>(null);

    // Fetch emergency numbers on mount
    useEffect(() => {
        fetchEmergencyNumbers(countryCode);
        if (userLocation) {
            fetchNearestHospital();
        }
    }, [countryCode, userLocation]);

    const fetchEmergencyNumbers = async (code: string) => {
        try {
            const res = await fetch(`/api/v1/emergency/numbers/${code}`);
            if (res.ok) {
                const data = await res.json();
                setEmergencyNumbers(data);
            }
        } catch (e) {
            // Use fallback numbers
            setEmergencyNumbers({ police: '911', ambulance: '911', fire: '911', general: '911' });
        }
    };

    const fetchNearestHospital = async () => {
        // Mock data - would fetch from API
        setNearestHospital({
            name: 'City General Hospital',
            distance: '1.2 km',
            address: '123 Medical Center Blvd'
        });
    };

    const handleCallEmergency = (number: string) => {
        window.location.href = `tel:${number}`;
    };

    const handleNavigateToHospital = () => {
        if (nearestHospital) {
            // Open maps with hospital destination
            window.open(`https://www.google.com/maps/search/hospital+near+me`, '_blank');
        }
    };

    const handleShareLocation = async () => {
        if (!userLocation) {
            alert('Location not available');
            return;
        }

        setIsSharing(true);
        try {
            const res = await fetch(`/api/v1/emergency/share-location?user_id=demo-user`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    latitude: userLocation.lat,
                    longitude: userLocation.lng,
                    duration_hours: 4
                })
            });

            if (res.ok) {
                const data = await res.json();
                setShareUrl(data.share_url);

                // Also share via native share API if available
                if (navigator.share) {
                    await navigator.share({
                        title: 'My Location',
                        text: 'I\'m sharing my live location with you',
                        url: data.share_url
                    });
                }
            }
        } catch (e) {
            console.error('Failed to share location:', e);
        } finally {
            setIsSharing(false);
        }
    };

    const handleSOS = () => {
        navigate('/emergency/sos');
    };

    return (
        <div className="emergency-mode">
            {/* Header */}
            <div className="emergency-header">
                <button className="close-button" onClick={() => navigate(-1)}>
                    <X size={24} />
                </button>
                <h1>
                    <Shield size={24} />
                    Emergency Mode
                </h1>
            </div>

            {/* SOS Button - Most prominent */}
            <button className="sos-mega-button" onClick={handleSOS}>
                <AlertTriangle size={48} />
                <span className="sos-text">SOS</span>
                <span className="sos-subtitle">Tap to alert all emergency contacts</span>
            </button>

            {/* Quick Actions Grid */}
            <div className="emergency-actions-grid">
                {/* Call Emergency */}
                <button
                    className="emergency-action-card call-emergency"
                    onClick={() => handleCallEmergency(emergencyNumbers?.general || '911')}
                >
                    <div className="action-icon">
                        <PhoneCall size={32} />
                    </div>
                    <div className="action-content">
                        <h3>Call Emergency</h3>
                        <span className="action-number">{emergencyNumbers?.general || '911'}</span>
                    </div>
                </button>

                {/* Call Police */}
                <button
                    className="emergency-action-card call-police"
                    onClick={() => handleCallEmergency(emergencyNumbers?.police || '911')}
                >
                    <div className="action-icon">
                        <Phone size={32} />
                    </div>
                    <div className="action-content">
                        <h3>Police</h3>
                        <span className="action-number">{emergencyNumbers?.police || '911'}</span>
                    </div>
                </button>

                {/* Navigate to Hospital */}
                <button
                    className="emergency-action-card hospital"
                    onClick={handleNavigateToHospital}
                >
                    <div className="action-icon">
                        <Hospital size={32} />
                    </div>
                    <div className="action-content">
                        <h3>Nearest Hospital</h3>
                        {nearestHospital && (
                            <span className="action-detail">{nearestHospital.distance}</span>
                        )}
                    </div>
                </button>

                {/* Share Location */}
                <button
                    className="emergency-action-card share-location"
                    onClick={handleShareLocation}
                    disabled={isSharing}
                >
                    <div className="action-icon">
                        <Share2 size={32} />
                    </div>
                    <div className="action-content">
                        <h3>Share Location</h3>
                        <span className="action-detail">
                            {isSharing ? 'Sharing...' : 'With contacts'}
                        </span>
                    </div>
                </button>
            </div>

            {/* More Emergency Numbers */}
            <div className="emergency-numbers-section">
                <h2>Emergency Numbers</h2>
                <div className="numbers-list">
                    <div className="number-item" onClick={() => handleCallEmergency(emergencyNumbers?.ambulance || '911')}>
                        <span className="number-label">Ambulance</span>
                        <span className="number-value">{emergencyNumbers?.ambulance || '911'}</span>
                    </div>
                    <div className="number-item" onClick={() => handleCallEmergency(emergencyNumbers?.fire || '911')}>
                        <span className="number-label">Fire</span>
                        <span className="number-value">{emergencyNumbers?.fire || '911'}</span>
                    </div>
                    {emergencyNumbers?.tourist_police && (
                        <div className="number-item" onClick={() => handleCallEmergency(emergencyNumbers.tourist_police!)}>
                            <span className="number-label">Tourist Police</span>
                            <span className="number-value">{emergencyNumbers.tourist_police}</span>
                        </div>
                    )}
                </div>
            </div>

            {/* Quick Links */}
            <div className="emergency-quick-links">
                <button className="quick-link hotline" onClick={() => navigate('/emergency/hotline')}>
                    🆘 Voice Hotline
                </button>
                <button className="quick-link" onClick={() => navigate('/emergency/contacts')}>
                    Emergency Contacts
                </button>
                <button className="quick-link" onClick={() => navigate('/emergency/phrases')}>
                    Emergency Phrases
                </button>
                <button className="quick-link" onClick={() => navigate('/emergency/checkin')}>
                    Safety Check-In
                </button>
                <button className="quick-link scam" onClick={() => navigate('/safety/scams')}>
                    🕵️ Scam Database
                </button>
                <button className="quick-link geo" onClick={() => navigate('/safety/geofence')}>
                    📍 Geofence Alerts
                </button>
            </div>

            {/* Current Location Display */}
            {userLocation && (
                <div className="current-location">
                    <MapPin size={16} />
                    <span>Location active: {userLocation.lat.toFixed(4)}, {userLocation.lng.toFixed(4)}</span>
                </div>
            )}

            {/* Share URL Display */}
            {shareUrl && (
                <div className="share-url-display">
                    <span>Share link copied!</span>
                    <input type="text" value={shareUrl} readOnly />
                </div>
            )}
        </div>
    );
}
