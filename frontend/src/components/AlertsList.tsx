import { useState, useEffect } from 'react'
import { MapPin, Clock, ChevronRight } from 'lucide-react'
import './AlertsList.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

interface AlertsListProps {
    location?: { lat: number; lng: number } | null
}

interface Alert {
    id: string
    type: string
    severity: string
    title: string
    description: string
    distance_km?: number
    direction?: string
    timestamp: string
    url?: string
}

export default function AlertsList({ location }: AlertsListProps) {
    const [alerts, setAlerts] = useState<Alert[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        fetchAlerts()
    }, [location])

    const fetchAlerts = async () => {
        setLoading(true)
        try {
            const lat = location?.lat || 48.8566
            const lng = location?.lng || 2.3522

            const response = await fetch(
                `${API_URL}/api/alerts/active?lat=${lat}&lng=${lng}&radius_km=100&country_name=France`
            )

            if (response.ok) {
                const data = await response.json()
                setAlerts(data || [])
            } else {
                setAlerts([])
            }
        } catch (error) {
            console.error('Error fetching alerts:', error)
            setAlerts([])
        }
        setLoading(false)
    }

    const getSeverityIcon = (severity: string) => {
        switch (severity) {
            case 'critical':
                return '🚨'
            case 'warning':
                return '⚠️'
            case 'advisory':
                return '📢'
            default:
                return 'ℹ️'
        }
    }

    const formatTime = (timestamp: string) => {
        try {
            const date = new Date(timestamp)
            return date.toLocaleDateString([], { month: 'short', day: 'numeric' })
        } catch {
            return 'Recent'
        }
    }

    if (loading) {
        return (
            <div className="alerts-loading">
                <div className="loading-spinner" />
                <span>Fetching real-time alerts...</span>
            </div>
        )
    }

    if (alerts.length === 0) {
        return (
            <div className="alerts-empty">
                <div className="empty-icon">✓</div>
                <span>No active alerts in your area</span>
                <small>Connected to live news feed</small>
            </div>
        )
    }

    return (
        <div className="alerts-list">
            {alerts.map(alert => (
                <a
                    key={alert.id}
                    href={alert.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={`alert-item alert-${alert.severity}`}
                >
                    <div className="alert-icon">
                        {getSeverityIcon(alert.severity)}
                    </div>
                    <div className="alert-content">
                        <div className="alert-header">
                            <span className="alert-title">{alert.title}</span>
                            <span className={`alert-badge badge-${alert.severity}`}>
                                {alert.severity}
                            </span>
                        </div>
                        <p className="alert-description">{alert.description}</p>
                        <div className="alert-meta">
                            {alert.distance_km && (
                                <span className="alert-distance">
                                    <MapPin size={12} />
                                    {alert.distance_km} km
                                </span>
                            )}
                            <span className="alert-time">
                                <Clock size={12} />
                                {formatTime(alert.timestamp)}
                            </span>
                            <span className="alert-type">{alert.type.replace('_', ' ')}</span>
                        </div>
                    </div>
                    <ChevronRight size={18} className="alert-arrow" />
                </a>
            ))}
        </div>
    )
}
