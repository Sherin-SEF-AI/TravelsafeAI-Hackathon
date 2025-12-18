import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, MapPin, AlertTriangle, Shield, Bell, Navigation, RefreshCw } from 'lucide-react';
import './GeofenceAlerts.css';

interface DangerZone {
    id: string;
    name: string;
    lat: number;
    lng: number;
    radius: number;
    severity: string;
    description: string;
    type: string;
}

interface Alert {
    zone: DangerZone;
    distance: number;
    status: 'inside' | 'approaching';
}

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export function GeofenceAlerts() {
    const navigate = useNavigate();
    const [zones, setZones] = useState<DangerZone[]>([]);
    const [alerts, setAlerts] = useState<Alert[]>([]);
    const [position, setPosition] = useState<{ lat: number; lng: number } | null>(null);
    const [tracking, setTracking] = useState(false);
    const [loading, setLoading] = useState(false);
    const [watchId, setWatchId] = useState<number | null>(null);

    useEffect(() => {
        fetch(`${API_BASE}/api/v1/geofence/zones`)
            .then(r => r.json())
            .then(setZones);
    }, []);

    const checkLocation = useCallback(async (lat: number, lng: number) => {
        try {
            const res = await fetch(`${API_BASE}/api/v1/geofence/check`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ lat, lng })
            });
            const data = await res.json();
            setAlerts(data.alerts || []);

            // Browser notification for inside alerts
            if (data.alerts.some((a: Alert) => a.status === 'inside')) {
                if ('Notification' in window && Notification.permission === 'granted') {
                    new Notification('⚠️ Danger Zone Alert!', {
                        body: 'You have entered a flagged area. Stay alert.',
                        icon: '/alert-icon.png'
                    });
                }
                // Vibrate
                if ('vibrate' in navigator) {
                    navigator.vibrate([300, 100, 300]);
                }
            }
        } catch (e) {
            console.error('Check failed:', e);
        }
    }, []);

    const startTracking = () => {
        if (!navigator.geolocation) {
            alert('Geolocation not supported');
            return;
        }

        // Request notification permission
        if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission();
        }

        setLoading(true);
        const id = navigator.geolocation.watchPosition(
            (pos) => {
                const { latitude, longitude } = pos.coords;
                setPosition({ lat: latitude, lng: longitude });
                checkLocation(latitude, longitude);
                setLoading(false);
                setTracking(true);
            },
            (err) => {
                console.error('Location error:', err);
                setLoading(false);
            },
            { enableHighAccuracy: true, timeout: 10000, maximumAge: 5000 }
        );
        setWatchId(id);
    };

    const stopTracking = () => {
        if (watchId !== null) {
            navigator.geolocation.clearWatch(watchId);
            setWatchId(null);
        }
        setTracking(false);
        setAlerts([]);
    };

    const getSeverityColor = (severity: string) => {
        switch (severity) {
            case 'high': return '#ef4444';
            case 'medium': return '#f59e0b';
            case 'low': return '#22c55e';
            default: return '#6b7280';
        }
    };

    const getTypeIcon = (type: string) => {
        const icons: Record<string, string> = {
            crime: '🚨', scam: '🕵️', protest: '📢', night: '🌙', natural: '🌊'
        };
        return icons[type] || '⚠️';
    };

    return (
        <div className="geofence-page">
            <header className="geofence-header">
                <button className="back-btn" onClick={() => navigate(-1)}>
                    <ArrowLeft size={20} />
                </button>
                <div>
                    <h1>📍 Geofence Alerts</h1>
                    <p>Real-time danger zone detection</p>
                </div>
            </header>

            {/* Location Status */}
            <div className={`location-status ${tracking ? 'active' : ''}`}>
                <div className="status-indicator">
                    {tracking ? <Navigation size={24} className="pulse" /> : <MapPin size={24} />}
                </div>
                <div className="status-text">
                    {loading && 'Getting location...'}
                    {tracking && position && `📍 ${position.lat.toFixed(4)}, ${position.lng.toFixed(4)}`}
                    {!tracking && !loading && 'Location tracking off'}
                </div>
                <button
                    className={`track-btn ${tracking ? 'stop' : 'start'}`}
                    onClick={tracking ? stopTracking : startTracking}
                    disabled={loading}
                >
                    {loading ? <RefreshCw size={18} className="spin" /> : null}
                    {tracking ? 'Stop' : 'Start'} Tracking
                </button>
            </div>

            {/* Active Alerts */}
            {alerts.length > 0 && (
                <div className="alerts-section">
                    <h3><Bell size={18} /> Active Alerts ({alerts.length})</h3>
                    {alerts.map((alert, i) => (
                        <div
                            key={i}
                            className={`alert-card ${alert.status}`}
                            style={{ borderColor: getSeverityColor(alert.zone.severity) }}
                        >
                            <div className="alert-icon" style={{ background: getSeverityColor(alert.zone.severity) }}>
                                {alert.status === 'inside' ? <AlertTriangle size={24} /> : <Navigation size={24} />}
                            </div>
                            <div className="alert-content">
                                <div className="alert-status">
                                    {alert.status === 'inside' ? '⚠️ INSIDE DANGER ZONE' : '→ Approaching Zone'}
                                </div>
                                <div className="alert-name">{getTypeIcon(alert.zone.type)} {alert.zone.name}</div>
                                <p className="alert-desc">{alert.zone.description}</p>
                                <div className="alert-distance">{alert.distance}m away</div>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Safe Status */}
            {tracking && alerts.length === 0 && (
                <div className="safe-status">
                    <Shield size={48} />
                    <h3>All Clear</h3>
                    <p>No danger zones detected near your location</p>
                </div>
            )}

            {/* Zones List */}
            <div className="zones-section">
                <h3>Known Danger Zones ({zones.length})</h3>
                <div className="zones-list">
                    {zones.map(zone => (
                        <div key={zone.id} className="zone-card">
                            <div
                                className="zone-severity"
                                style={{ background: getSeverityColor(zone.severity) }}
                            >
                                {zone.severity.toUpperCase()}
                            </div>
                            <div className="zone-info">
                                <div className="zone-name">{getTypeIcon(zone.type)} {zone.name}</div>
                                <p className="zone-desc">{zone.description}</p>
                                <div className="zone-meta">
                                    <span>📍 {zone.lat.toFixed(2)}, {zone.lng.toFixed(2)}</span>
                                    <span>Radius: {zone.radius}km</span>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
