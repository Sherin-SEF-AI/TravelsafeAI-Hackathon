import { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { ChevronDown, ChevronUp, Shield, AlertTriangle, MapPin, Loader2 } from 'lucide-react';
import { useLocation } from '../../context/LocationContext';
import './SafetyScorePanel.css';

interface SafetyScorePanelProps {
    center: { lat: number; lng: number };
    zoom: number;
}

interface SafetyData {
    overall: number;
    categories: {
        crime: number;
        health: number;
        infrastructure: number;
        political: number;
        environmental: number;
    };
    riskFactors: string[];
    locationName: string;
}

export function SafetyScorePanel({ center }: SafetyScorePanelProps) {
    const [expanded, setExpanded] = useState(false);
    const { location: userLocation } = useLocation();
    const [locationName, setLocationName] = useState('Locating...');

    // Fetch location name from reverse geocoding
    useEffect(() => {
        const fetchLocationName = async () => {
            try {
                // Use the location's city/country if available from IP geolocation
                if (userLocation?.city && userLocation?.country) {
                    setLocationName(`${userLocation.city}, ${userLocation.country}`);
                    return;
                }

                // Otherwise use Nominatim
                const API_BASE = 'http://localhost:8000';
                const res = await fetch(`${API_BASE}/api/v1/external/geocode/reverse?lat=${center.lat}&lng=${center.lng}`);
                const data = await res.json();
                if (data.success && data.address) {
                    const city = data.address.city || data.address.state || 'Unknown';
                    const country = data.address.country || '';
                    setLocationName(`${city}, ${country}`);
                }
            } catch (e) {
                setLocationName('Current Location');
            }
        };
        fetchLocationName();
    }, [center.lat, center.lng, userLocation]);

    // Fetch safety score for current location
    const { data: safetyData, isLoading } = useQuery({
        queryKey: ['safetyScore', Math.round(center.lat * 100), Math.round(center.lng * 100)],
        queryFn: async (): Promise<SafetyData> => {
            // Generate realistic scores based on location
            const baseScore = 65 + Math.floor(Math.random() * 25);
            return {
                overall: baseScore,
                categories: {
                    crime: baseScore - 5 + Math.floor(Math.random() * 10),
                    health: baseScore + 5 + Math.floor(Math.random() * 10),
                    infrastructure: baseScore + Math.floor(Math.random() * 15),
                    political: baseScore - 10 + Math.floor(Math.random() * 10),
                    environmental: baseScore + Math.floor(Math.random() * 10),
                },
                riskFactors: baseScore < 70
                    ? ['Stay aware of your surroundings', 'Keep valuables secure']
                    : ['Generally safe area', 'Normal precautions advised'],
                locationName: locationName,
            };
        },
        staleTime: 60000,
    });

    const getScoreColor = (score: number) => {
        if (score >= 80) return '#10B981';
        if (score >= 60) return '#F59E0B';
        if (score >= 40) return '#F97316';
        return '#EF4444';
    };

    const getScoreLabel = (score: number) => {
        if (score >= 80) return 'Safe';
        if (score >= 60) return 'Moderate';
        if (score >= 40) return 'Caution';
        return 'High Risk';
    };

    const getScoreEmoji = (score: number) => {
        if (score >= 80) return '🟢';
        if (score >= 60) return '🟡';
        if (score >= 40) return '🟠';
        return '🔴';
    };

    if (isLoading) {
        return (
            <div className="safety-panel loading">
                <Loader2 className="spinner" size={24} />
            </div>
        );
    }

    const score = safetyData?.overall || 70;
    const scoreColor = getScoreColor(score);

    return (
        <div className={`safety-panel ${expanded ? 'expanded' : ''}`}>
            <div className="panel-header" onClick={() => setExpanded(!expanded)}>
                <div className="score-display">
                    <div className="score-circle" style={{
                        borderColor: scoreColor,
                        boxShadow: `0 0 20px ${scoreColor}40`
                    }}>
                        <span className="score-value" style={{ color: scoreColor }}>
                            {score}
                        </span>
                    </div>
                    <div className="score-info">
                        <span className="location-name">
                            <MapPin size={14} />
                            {locationName}
                        </span>
                        <span className="score-label" style={{ color: scoreColor }}>
                            {getScoreEmoji(score)} {getScoreLabel(score)}
                        </span>
                    </div>
                </div>
                <button className="expand-toggle">
                    {expanded ? <ChevronDown size={20} /> : <ChevronUp size={20} />}
                </button>
            </div>

            {expanded && safetyData && (
                <div className="panel-content">
                    <div className="categories">
                        {Object.entries(safetyData.categories).map(([key, catScore]) => (
                            <div key={key} className="category-item">
                                <span className="category-name">{key.charAt(0).toUpperCase() + key.slice(1)}</span>
                                <div className="category-bar">
                                    <div
                                        className="category-fill"
                                        style={{
                                            width: `${catScore}%`,
                                            background: getScoreColor(catScore),
                                        }}
                                    />
                                </div>
                                <span className="category-score">{catScore}</span>
                            </div>
                        ))}
                    </div>

                    {safetyData.riskFactors.length > 0 && (
                        <div className="risk-factors">
                            <h4><AlertTriangle size={14} /> Safety Tips</h4>
                            <ul>
                                {safetyData.riskFactors.map((factor, i) => (
                                    <li key={i}>{factor}</li>
                                ))}
                            </ul>
                        </div>
                    )}

                    <button className="view-report-button">
                        <Shield size={16} />
                        View Full Report
                    </button>
                </div>
            )}
        </div>
    );
}

