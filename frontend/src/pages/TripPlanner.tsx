import { useState, useEffect } from 'react'
import {
    Plane,
    Plus,
    Calendar,
    MapPin,
    Shield,
    Check,
    AlertTriangle,
    Syringe,
    Phone,
    Loader2,
    ChevronRight,
    X
} from 'lucide-react'
import './TripPlanner.css'

interface TripAnalysis {
    destination: string;
    safety_score: {
        overall: number;
        crime: number;
        political: number;
        health: number;
        environmental: number;
        tourism: number;
    } | null;
    advisories: Array<{
        source: string;
        level: string;
        title: string;
        details?: string;
    }> | null;
}

interface Trip {
    id: string;
    name: string;
    destinations: string[];
    dates: string;
    status: 'upcoming' | 'active' | 'completed';
    safetyScore: number;
    analysis?: TripAnalysis[];
    vaccinations?: string[];
    emergencyNumbers?: Record<string, string>;
}

export default function TripPlanner() {
    const [trips, setTrips] = useState<Trip[]>(() => {
        const saved = localStorage.getItem('travelsafe_trips');
        return saved ? JSON.parse(saved) : [
            {
                id: 'demo_trip',
                name: 'Tokyo Adventure',
                destinations: ['Tokyo', 'Kyoto'],
                dates: 'Dec 20 - Jan 5',
                status: 'upcoming',
                safetyScore: 92
            }
        ];
    });
    const [showCreate, setShowCreate] = useState(false);
    const [showBriefing, setShowBriefing] = useState<Trip | null>(null);
    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [newTrip, setNewTrip] = useState({
        name: '',
        destination: '',
        startDate: '',
        endDate: '',
        travelers: 1
    });

    // Save trips to localStorage
    useEffect(() => {
        localStorage.setItem('travelsafe_trips', JSON.stringify(trips));
    }, [trips]);

    const fetchTripAnalysis = async (destinations: string[]): Promise<TripAnalysis[]> => {
        try {
            const destString = destinations.join(',');
            const response = await fetch(`/api/v1/ai/trip-analysis?destinations=${encodeURIComponent(destString)}`);
            if (response.ok) {
                const data = await response.json();
                return data.analyses || [];
            }
        } catch (error) {
            console.error('Failed to fetch trip analysis:', error);
        }
        return [];
    };

    const handleCreateTrip = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsAnalyzing(true);

        // Get AI analysis for the destination
        const destinations = newTrip.destination.split(',').map(d => d.trim());
        const analyses = await fetchTripAnalysis(destinations);

        // Calculate average safety score
        const scores = analyses
            .filter(a => a.safety_score)
            .map(a => a.safety_score!.overall);
        const avgScore = scores.length > 0
            ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length)
            : 70;

        // Extract vaccinations from all destinations
        const vaccinations = destinations.length > 0
            ? ['Hepatitis A', 'Routine vaccines'] // Would come from API
            : [];

        const trip: Trip = {
            id: `trip_${Date.now()}`,
            name: newTrip.name,
            destinations,
            dates: `${newTrip.startDate} - ${newTrip.endDate}`,
            status: 'upcoming',
            safetyScore: avgScore,
            analysis: analyses,
            vaccinations,
            emergencyNumbers: { general: '112' }
        };

        setTrips([...trips, trip]);
        setShowCreate(false);
        setNewTrip({ name: '', destination: '', startDate: '', endDate: '', travelers: 1 });
        setIsAnalyzing(false);

        // Show briefing for the new trip
        setShowBriefing(trip);
    };

    const getScoreColor = (score: number) => {
        if (score >= 80) return '#10B981';
        if (score >= 60) return '#FBBF24';
        return '#EF4444';
    };

    const getScoreEmoji = (score: number) => {
        if (score >= 80) return '🟢';
        if (score >= 60) return '🟡';
        return '🔴';
    };

    const deleteTrip = (tripId: string) => {
        setTrips(trips.filter(t => t.id !== tripId));
    };

    return (
        <div className="trip-planner">
            <div className="planner-header">
                <div>
                    <h1>
                        <Plane size={28} />
                        Trip Planner
                    </h1>
                    <p>Plan your travels with AI-powered safety intelligence</p>
                </div>
                <button
                    className="btn btn-primary"
                    onClick={() => setShowCreate(true)}
                >
                    <Plus size={18} />
                    New Trip
                </button>
            </div>

            <div className="trips-grid">
                {trips.length === 0 ? (
                    <div className="empty-trips">
                        <Plane size={64} />
                        <h3>No trips planned yet</h3>
                        <p>Create your first trip to get AI-generated safety briefings</p>
                        <button
                            className="btn btn-primary"
                            onClick={() => setShowCreate(true)}
                        >
                            <Plus size={18} />
                            Plan a Trip
                        </button>
                    </div>
                ) : (
                    trips.map(trip => (
                        <div key={trip.id} className="trip-card glass-card">
                            <div className="trip-header">
                                <h3>{trip.name}</h3>
                                <span className={`status-badge status-${trip.status}`}>
                                    {trip.status}
                                </span>
                            </div>

                            <div className="trip-details">
                                <div className="trip-info">
                                    <MapPin size={16} />
                                    <span>{trip.destinations.join(' → ')}</span>
                                </div>
                                <div className="trip-info">
                                    <Calendar size={16} />
                                    <span>{trip.dates}</span>
                                </div>
                            </div>

                            <div className="trip-safety">
                                <div className="safety-indicator">
                                    <Shield size={18} />
                                    <span className="safety-label">Safety Score</span>
                                    <span
                                        className="safety-value"
                                        style={{ color: getScoreColor(trip.safetyScore) }}
                                    >
                                        {getScoreEmoji(trip.safetyScore)} {trip.safetyScore}/100
                                    </span>
                                </div>
                            </div>

                            <div className="trip-actions">
                                <button
                                    className="btn btn-secondary"
                                    onClick={() => setShowBriefing(trip)}
                                >
                                    View Briefing
                                    <ChevronRight size={16} />
                                </button>
                                <button
                                    className="action-btn delete"
                                    onClick={() => deleteTrip(trip.id)}
                                    title="Delete trip"
                                >
                                    <X size={18} />
                                </button>
                            </div>
                        </div>
                    ))
                )}
            </div>

            <div className="features-section">
                <h2>AI-Powered Features</h2>
                <div className="features-grid">
                    <div className="feature-card">
                        <div className="feature-icon">🤖</div>
                        <h4>AI Safety Analysis</h4>
                        <p>GPT-powered risk assessment for every destination</p>
                    </div>
                    <div className="feature-card">
                        <div className="feature-icon">💉</div>
                        <h4>Vaccination Guide</h4>
                        <p>Required and recommended vaccinations</p>
                    </div>
                    <div className="feature-card">
                        <div className="feature-icon">🚨</div>
                        <h4>Travel Advisories</h4>
                        <p>Real-time alerts from US State Dept & UK FCDO</p>
                    </div>
                    <div className="feature-card">
                        <div className="feature-icon">📞</div>
                        <h4>Emergency Contacts</h4>
                        <p>Local emergency numbers and embassy info</p>
                    </div>
                </div>
            </div>

            {/* Create Trip Modal */}
            {showCreate && (
                <div className="premium-overlay" onClick={() => !isAnalyzing && setShowCreate(false)}>
                    <div className="premium-modal" onClick={e => e.stopPropagation()}>
                        <div className="trip-header">
                            <h2>Plan New Trip</h2>
                            {!isAnalyzing && (
                                <button className="close-btn" onClick={() => setShowCreate(false)} style={{ background: 'none', border: 'none', cursor: 'pointer' }}>
                                    <X size={20} />
                                </button>
                            )}
                        </div>
                        <form onSubmit={handleCreateTrip}>
                            <div className="form-group" style={{ marginBottom: '20px' }}>
                                <label style={{ display: 'block', marginBottom: '8px', fontWeight: '600' }}>Trip Name</label>
                                <input
                                    type="text"
                                    placeholder="e.g., Summer Vacation"
                                    value={newTrip.name}
                                    onChange={e => setNewTrip({ ...newTrip, name: e.target.value })}
                                    required
                                    disabled={isAnalyzing}
                                />
                            </div>

                            <div className="form-group" style={{ marginBottom: '24px' }}>
                                <label style={{ display: 'block', marginBottom: '8px', fontWeight: '600' }}>Destinations (comma-separated)</label>
                                <input
                                    type="text"
                                    placeholder="e.g., Paris, Rome, Barcelona"
                                    value={newTrip.destination}
                                    onChange={e => setNewTrip({ ...newTrip, destination: e.target.value })}
                                    required
                                    disabled={isAnalyzing}
                                />
                                <span style={{ fontSize: '0.85rem', color: 'gray', marginTop: '4px', display: 'block' }}>AI will analyze safety for each destination</span>
                            </div>

                            <div className="form-row">
                                <div className="form-group">
                                    <label>Start Date</label>
                                    <input
                                        type="date"
                                        value={newTrip.startDate}
                                        onChange={e => setNewTrip({ ...newTrip, startDate: e.target.value })}
                                        required
                                        disabled={isAnalyzing}
                                    />
                                </div>
                                <div className="form-group">
                                    <label>End Date</label>
                                    <input
                                        type="date"
                                        value={newTrip.endDate}
                                        onChange={e => setNewTrip({ ...newTrip, endDate: e.target.value })}
                                        required
                                        disabled={isAnalyzing}
                                    />
                                </div>
                            </div>

                            <div className="form-group">
                                <label>Number of Travelers</label>
                                <input
                                    type="number"
                                    min="1"
                                    value={newTrip.travelers}
                                    onChange={e => setNewTrip({ ...newTrip, travelers: parseInt(e.target.value) })}
                                    disabled={isAnalyzing}
                                />
                            </div>

                            <div className="modal-actions">
                                <button
                                    type="button"
                                    className="btn btn-secondary"
                                    onClick={() => setShowCreate(false)}
                                    disabled={isAnalyzing}
                                >
                                    Cancel
                                </button>
                                <button type="submit" className="btn btn-primary" disabled={isAnalyzing}>
                                    {isAnalyzing ? (
                                        <>
                                            <Loader2 size={18} className="spin" />
                                            Analyzing...
                                        </>
                                    ) : (
                                        <>
                                            <Check size={18} />
                                            Create Trip
                                        </>
                                    )}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* Trip Briefing Modal */}
            {showBriefing && (
                <div className="modal-overlay" onClick={() => setShowBriefing(null)}>
                    <div className="modal briefing-modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <h2>
                                <Shield size={24} />
                                Safety Briefing: {showBriefing.name}
                            </h2>
                            <button className="close-btn" onClick={() => setShowBriefing(null)}>
                                <X size={20} />
                            </button>
                        </div>

                        <div className="briefing-content">
                            {/* Overall Score */}
                            <div className="briefing-section score-section">
                                <div className="overall-score" style={{ borderColor: getScoreColor(showBriefing.safetyScore) }}>
                                    <span className="score-number">{showBriefing.safetyScore}</span>
                                    <span className="score-label">Overall Safety</span>
                                </div>
                                <div className="score-breakdown">
                                    <h4>Trip: {showBriefing.destinations.join(' → ')}</h4>
                                    <p>{showBriefing.dates}</p>
                                </div>
                            </div>

                            {/* Advisories */}
                            <div className="briefing-section">
                                <h3>
                                    <AlertTriangle size={18} />
                                    Travel Advisories
                                </h3>
                                <div className="advisory-list">
                                    {showBriefing.analysis?.map((a, i) => (
                                        a.advisories?.map((adv, j) => (
                                            <div key={`${i}-${j}`} className="advisory-item">
                                                <span className={`advisory-level level-${adv.level.toLowerCase().replace(/\s/g, '-')}`}>
                                                    {adv.level}
                                                </span>
                                                <div>
                                                    <strong>{adv.source}</strong>: {adv.title}
                                                    {adv.details && <p>{adv.details}</p>}
                                                </div>
                                            </div>
                                        ))
                                    )) || (
                                            <p className="no-data">No specific advisories found</p>
                                        )}
                                </div>
                            </div>

                            {/* Vaccinations */}
                            <div className="briefing-section">
                                <h3>
                                    <Syringe size={18} />
                                    Recommended Vaccinations
                                </h3>
                                <div className="vaccination-list">
                                    {['Hepatitis A', 'Hepatitis B', 'Typhoid', 'Routine vaccines'].map((vax, i) => (
                                        <span key={i} className="vaccination-tag">
                                            {vax}
                                        </span>
                                    ))}
                                </div>
                            </div>

                            {/* Emergency Numbers */}
                            <div className="briefing-section">
                                <h3>
                                    <Phone size={18} />
                                    Emergency Numbers
                                </h3>
                                <div className="emergency-grid">
                                    <div className="emergency-item">
                                        <span className="emergency-type">General</span>
                                        <span className="emergency-number">112</span>
                                    </div>
                                    <div className="emergency-item">
                                        <span className="emergency-type">Police</span>
                                        <span className="emergency-number">17</span>
                                    </div>
                                    <div className="emergency-item">
                                        <span className="emergency-type">Ambulance</span>
                                        <span className="emergency-number">15</span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="modal-actions">
                            <button className="btn btn-primary" onClick={() => setShowBriefing(null)}>
                                Got It
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}
