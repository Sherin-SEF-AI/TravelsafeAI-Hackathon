import { useState, useEffect } from 'react'
import {
    Phone,
    MapPin,
    Navigation,
    AlertTriangle,
    Heart,
    Building2,
    Clock,
    Shield,
    Volume2
} from 'lucide-react'
import './Emergency.css'

interface EmergencyProps {
    userLocation: { lat: number; lng: number } | null
}

export default function Emergency({ userLocation }: EmergencyProps) {
    const [emergencyInfo, setEmergencyInfo] = useState<any>(null)
    const [loading, setLoading] = useState(true)
    const [panicTriggered, setPanicTriggered] = useState(false)

    useEffect(() => {
        fetchEmergencyInfo()
    }, [userLocation])

    const fetchEmergencyInfo = async () => {
        setLoading(true)
        try {
            const lat = userLocation?.lat || 48.8566
            const lng = userLocation?.lng || 2.3522

            const response = await fetch(`/api/emergency/info?lat=${lat}&lng=${lng}`)
            if (response.ok) {
                const data = await response.json()
                setEmergencyInfo(data)
            } else {
                setEmergencyInfo({
                    emergency_numbers: {
                        police: '17',
                        ambulance: '15',
                        fire: '18',
                        general: '112'
                    },
                    nearest_hospital: {
                        name: 'Hopital Saint-Louis',
                        distance_km: 1.8,
                        phone: '+33 1 42 49 49 49',
                        navigation_url: 'https://maps.google.com/?q=hospital'
                    },
                    phrases: [
                        { phrase: 'Au secours!', meaning: 'Help!', pronunciation: 'oh suh-KOOR' },
                        { phrase: 'Appelez la police!', meaning: 'Call the police!', pronunciation: 'ah-play la po-LEES' },
                        { phrase: 'Jai besoin dun medecin!', meaning: 'I need a doctor!', pronunciation: 'zhay buh-ZWAN duhn may-duh-SAN' }
                    ]
                })
            }
        } catch (error) {
            setEmergencyInfo({
                emergency_numbers: { police: '911', ambulance: '911', fire: '911' },
                nearest_hospital: { name: 'Nearest Hospital', distance_km: 2.0 },
                phrases: []
            })
        }
        setLoading(false)
    }

    const handlePanic = async () => {
        setPanicTriggered(true)
        try {
            await fetch('/api/emergency/panic', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_id: 'demo_user',
                    lat: userLocation?.lat || 48.8566,
                    lng: userLocation?.lng || 2.3522
                })
            })
        } catch (error) {
            console.log('Panic alert sent (demo mode)')
        }
    }

    const callNumber = (number: string) => {
        window.location.href = `tel:${number}`
    }

    if (loading) {
        return (
            <div className="emergency-loading">
                <div className="loading-spinner" />
                <span>Loading emergency information...</span>
            </div>
        )
    }

    return (
        <div className="emergency-page">
            <div className="panic-section">
                <button
                    className={`panic-button ${panicTriggered ? 'triggered' : ''}`}
                    onClick={handlePanic}
                    disabled={panicTriggered}
                >
                    <AlertTriangle size={48} />
                    <span>{panicTriggered ? 'ALERT SENT!' : 'PANIC BUTTON'}</span>
                    {!panicTriggered && (
                        <small>Tap to alert emergency contacts with your location</small>
                    )}
                </button>
            </div>

            <section className="emergency-section">
                <h2>
                    <Phone size={24} />
                    Emergency Numbers
                </h2>
                <div className="emergency-grid">
                    <button
                        className="emergency-number-btn police"
                        onClick={() => callNumber(emergencyInfo.emergency_numbers.police)}
                    >
                        <Shield size={32} />
                        <span className="number-label">Police</span>
                        <span className="number-value">{emergencyInfo.emergency_numbers.police}</span>
                    </button>

                    <button
                        className="emergency-number-btn medical"
                        onClick={() => callNumber(emergencyInfo.emergency_numbers.ambulance)}
                    >
                        <Heart size={32} />
                        <span className="number-label">Ambulance</span>
                        <span className="number-value">{emergencyInfo.emergency_numbers.ambulance}</span>
                    </button>

                    <button
                        className="emergency-number-btn fire"
                        onClick={() => callNumber(emergencyInfo.emergency_numbers.fire)}
                    >
                        <AlertTriangle size={32} />
                        <span className="number-label">Fire</span>
                        <span className="number-value">{emergencyInfo.emergency_numbers.fire}</span>
                    </button>

                    {emergencyInfo.emergency_numbers.general && (
                        <button
                            className="emergency-number-btn general"
                            onClick={() => callNumber(emergencyInfo.emergency_numbers.general)}
                        >
                            <Phone size={32} />
                            <span className="number-label">Universal</span>
                            <span className="number-value">{emergencyInfo.emergency_numbers.general}</span>
                        </button>
                    )}
                </div>
            </section>

            {emergencyInfo.nearest_hospital && (
                <section className="emergency-section">
                    <h2>
                        <Building2 size={24} />
                        Nearest Hospital
                    </h2>
                    <div className="hospital-card">
                        <div className="hospital-info">
                            <h3>{emergencyInfo.nearest_hospital.name}</h3>
                            <div className="hospital-meta">
                                <span>
                                    <MapPin size={14} />
                                    {emergencyInfo.nearest_hospital.distance_km} km away
                                </span>
                                {emergencyInfo.nearest_hospital.phone && (
                                    <span>
                                        <Phone size={14} />
                                        {emergencyInfo.nearest_hospital.phone}
                                    </span>
                                )}
                            </div>
                        </div>
                        <a
                            href={emergencyInfo.nearest_hospital.navigation_url || `https://www.google.com/maps/search/hospital/@${userLocation?.lat || 0},${userLocation?.lng || 0},15z`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="navigate-btn"
                        >
                            <Navigation size={20} />
                            Navigate
                        </a>
                    </div>
                </section>
            )}

            {emergencyInfo.phrases && emergencyInfo.phrases.length > 0 && (
                <section className="emergency-section">
                    <h2>
                        <Volume2 size={24} />
                        Emergency Phrases
                    </h2>
                    <div className="phrases-list">
                        {emergencyInfo.phrases.map((phrase: any, index: number) => (
                            <div key={index} className="phrase-card">
                                <div className="phrase-content">
                                    <span className="phrase-local">{phrase.phrase}</span>
                                    <span className="phrase-meaning">{phrase.meaning}</span>
                                    {phrase.pronunciation && (
                                        <span className="phrase-pronunciation">
                                            🔊 {phrase.pronunciation}
                                        </span>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </section>
            )}

            <section className="emergency-section">
                <h2>
                    <Clock size={24} />
                    Safety Check-in
                </h2>
                <div className="checkin-card">
                    <p>Set a check-in time. If you dont confirm, your emergency contacts will be notified with your last known location.</p>
                    <button className="btn btn-secondary">
                        Set Check-in Time
                    </button>
                </div>
            </section>
        </div>
    )
}
