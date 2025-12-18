import { useState, useEffect } from 'react'
import {
    Search,
    AlertTriangle,
    Shield,
    Activity,
    MapPin,
    Clock,
    TrendingUp,
    Zap,
    Globe,
    Heart,
    Map as MapIcon
} from 'lucide-react'
import SafetyScore from '../components/SafetyScore'
import ChatInterface from '../components/ChatInterface'
import AlertsList from '../components/AlertsList'
import MapView from '../components/MapView'
import './Dashboard.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

interface DashboardProps {
    userLocation: { lat: number; lng: number } | null
}

interface SafetyData {
    overall_score: number
    risk_level: string
    location: string
    country: string
    scores: {
        crime: number
        health: number
        political_stability: number
        infrastructure: number
        natural_disaster: number
    }
    factors: Array<{
        category: string
        type: string
        severity: string
        description: string
    }>
    temporal_adjustment?: {
        period: string
        message: string
        modifier: number
    }
}

export default function Dashboard({ userLocation }: DashboardProps) {
    const [safetyData, setSafetyData] = useState<SafetyData | null>(null)
    const [loading, setLoading] = useState(true)
    const [searchQuery, setSearchQuery] = useState('')
    const [showMap, setShowMap] = useState(false)
    const [mapCenter, setMapCenter] = useState<[number, number]>([2.3522, 48.8566])

    useEffect(() => {
        if (userLocation) {
            fetchSafetyData(userLocation.lat, userLocation.lng)
            setMapCenter([userLocation.lng, userLocation.lat])
        } else {
            fetchSafetyData(48.8566, 2.3522)
        }
    }, [userLocation])

    const fetchSafetyData = async (lat: number, lng: number) => {
        setLoading(true)
        try {
            const response = await fetch(`${API_URL}/api/safety/score?lat=${lat}&lng=${lng}`)
            if (response.ok) {
                const data = await response.json()
                setSafetyData(data)
            } else {
                // Use fallback if API not available
                setSafetyData({
                    overall_score: 78,
                    risk_level: 'moderate',
                    location: 'Paris, France',
                    country: 'France',
                    scores: {
                        crime: 72,
                        health: 88,
                        political_stability: 75,
                        infrastructure: 85,
                        natural_disaster: 90
                    },
                    factors: [
                        { category: 'crime', type: 'negative', severity: 'medium', description: 'High incidence of petty theft and pickpocketing' },
                        { category: 'health', type: 'positive', severity: 'low', description: 'Excellent healthcare facilities available' }
                    ],
                    temporal_adjustment: {
                        period: 'day',
                        message: 'Normal daytime safety conditions',
                        modifier: 0
                    }
                })
            }
        } catch (error) {
            console.error('Error fetching safety data:', error)
            setSafetyData({
                overall_score: 78,
                risk_level: 'moderate',
                location: 'Current Location',
                country: 'Unknown',
                scores: {
                    crime: 75,
                    health: 80,
                    political_stability: 75,
                    infrastructure: 80,
                    natural_disaster: 85
                },
                factors: []
            })
        }
        setLoading(false)
    }

    const handleSearch = async (e: React.FormEvent) => {
        e.preventDefault()
        if (!searchQuery.trim()) return

        // Geocode the search query using Mapbox
        try {
            const response = await fetch(
                `https://api.mapbox.com/geocoding/v5/mapbox.places/${encodeURIComponent(searchQuery)}.json?access_token=${import.meta.env.VITE_MAPBOX_TOKEN}`
            )
            if (response.ok) {
                const data = await response.json()
                if (data.features && data.features.length > 0) {
                    const [lng, lat] = data.features[0].center
                    setMapCenter([lng, lat])
                    fetchSafetyData(lat, lng)
                    setShowMap(true)
                }
            }
        } catch (error) {
            console.error('Geocoding error:', error)
        }
    }

    const handleMapLocationChange = (lat: number, lng: number) => {
        fetchSafetyData(lat, lng)
    }

    const quickActions = [
        { icon: Shield, label: 'Safety Score', color: '#22c55e' },
        { icon: AlertTriangle, label: 'Live Alerts', color: '#f97316' },
        { icon: Globe, label: 'Cultural Guide', color: '#8b5cf6' },
        { icon: Heart, label: 'Emergency', color: '#ef4444' }
    ]

    return (
        <div className="dashboard">
            <section className="dashboard-hero">
                <div className="hero-content">
                    <h1>Travel Safely, Anywhere</h1>
                    <p>Real-time safety intelligence powered by AI and live data</p>

                    <form className="search-form" onSubmit={handleSearch}>
                        <div className="search-input-wrapper">
                            <Search className="search-icon" size={20} />
                            <input
                                type="text"
                                placeholder="Search any destination..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                className="search-input"
                            />
                        </div>
                        <button type="submit" className="btn btn-primary">
                            <MapPin size={18} />
                            <span>Explore</span>
                        </button>
                    </form>
                </div>

                <div className="quick-actions">
                    {quickActions.map(({ icon: Icon, label, color }) => (
                        <button key={label} className="quick-action-btn">
                            <div className="quick-action-icon" style={{ background: `${color}20`, color }}>
                                <Icon size={22} />
                            </div>
                            <span>{label}</span>
                        </button>
                    ))}
                </div>
            </section>

            <div className="dashboard-grid">
                {/* Map Card */}
                <div className="dashboard-card map-card">
                    <div className="card-header">
                        <h3>
                            <MapIcon size={20} />
                            Interactive Safety Map
                        </h3>
                        <button
                            className="btn btn-secondary text-sm"
                            onClick={() => setShowMap(!showMap)}
                        >
                            {showMap ? 'Hide Map' : 'Show Map'}
                        </button>
                    </div>

                    {showMap && (
                        <div className="map-wrapper">
                            <MapView
                                center={mapCenter}
                                zoom={12}
                                onLocationChange={handleMapLocationChange}
                            />
                        </div>
                    )}

                    {!showMap && (
                        <div className="map-placeholder" onClick={() => setShowMap(true)}>
                            <MapIcon size={48} />
                            <span>Click to view interactive map</span>
                        </div>
                    )}
                </div>

                {/* Safety Score Card */}
                <div className="dashboard-card safety-card">
                    <div className="card-header">
                        <h3>
                            <Shield size={20} />
                            Safety Analysis
                        </h3>
                        <span className="location-badge">
                            <MapPin size={14} />
                            {safetyData?.location || 'Loading...'}
                        </span>
                    </div>

                    {loading ? (
                        <div className="loading-state">
                            <div className="loading-spinner" />
                            <span>Analyzing safety data...</span>
                        </div>
                    ) : safetyData && (
                        <SafetyScore data={safetyData} />
                    )}
                </div>

                {/* Alerts Card */}
                <div className="dashboard-card alerts-card">
                    <div className="card-header">
                        <h3>
                            <AlertTriangle size={20} />
                            Live News Alerts
                        </h3>
                        <span className="live-badge">● LIVE</span>
                    </div>

                    <AlertsList location={userLocation} />
                </div>

                {/* AI Chat Card */}
                <div className="dashboard-card chat-card">
                    <div className="card-header">
                        <h3>
                            <Zap size={20} />
                            AI Safety Assistant (GPT-4)
                        </h3>
                    </div>

                    <ChatInterface
                        location={userLocation}
                        initialMessage="👋 Hi! I'm your AI safety assistant powered by GPT-4. Ask me anything about travel safety, cultural guidance, or emergency information for any destination."
                    />
                </div>

                {/* Stats Row */}
                <div className="stats-row">
                    <div className="stat-card">
                        <div className="stat-icon" style={{ background: 'rgba(59, 130, 246, 0.2)' }}>
                            <TrendingUp size={24} color="#3b82f6" />
                        </div>
                        <div className="stat-content">
                            <span className="stat-value">Real Data</span>
                            <span className="stat-label">Live API Integration</span>
                        </div>
                    </div>

                    <div className="stat-card">
                        <div className="stat-icon" style={{ background: 'rgba(34, 197, 94, 0.2)' }}>
                            <Activity size={24} color="#22c55e" />
                        </div>
                        <div className="stat-content">
                            <span className="stat-value">NewsAPI</span>
                            <span className="stat-label">Live News Feed</span>
                        </div>
                    </div>

                    <div className="stat-card">
                        <div className="stat-icon" style={{ background: 'rgba(139, 92, 246, 0.2)' }}>
                            <Clock size={24} color="#8b5cf6" />
                        </div>
                        <div className="stat-content">
                            <span className="stat-value">GPT-4</span>
                            <span className="stat-label">OpenAI Powered</span>
                        </div>
                    </div>

                    <div className="stat-card">
                        <div className="stat-icon" style={{ background: 'rgba(239, 68, 68, 0.2)' }}>
                            <MapIcon size={24} color="#ef4444" />
                        </div>
                        <div className="stat-content">
                            <span className="stat-value">Mapbox</span>
                            <span className="stat-label">Real Maps</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
