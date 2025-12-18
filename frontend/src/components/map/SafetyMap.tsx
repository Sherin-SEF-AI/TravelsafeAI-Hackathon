import { useEffect, useRef, useState } from 'react';
import mapboxgl from 'mapbox-gl';
import { useLocation } from '../../context/LocationContext';
import { SafetyZoneLayer } from './layers/SafetyZoneLayer';
import { IncidentMarkerLayer } from './layers/IncidentMarkerLayer';
import { POILayer } from './layers/POILayer';
import { UserLocationMarker } from './UserLocationMarker';
import { MapSearch } from './MapSearch';
import { SafetyScorePanel } from './SafetyScorePanel';
import { QuickActionsMenu } from './QuickActionsMenu';
import 'mapbox-gl/dist/mapbox-gl.css';
import './SafetyMap.css';

// Get token from environment
const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN || '';

interface SafetyMapProps {
    onSOS?: () => void;
}

export function SafetyMap({ onSOS }: SafetyMapProps) {
    const mapContainer = useRef<HTMLDivElement>(null);
    const map = useRef<mapboxgl.Map | null>(null);
    const { location: userLocation } = useLocation();

    const [mapLoaded, setMapLoaded] = useState(false);
    const [mapError, setMapError] = useState<string | null>(null);
    const [mapCenter, setMapCenter] = useState({ lat: 48.8566, lng: 2.3522 });
    const [mapZoom, setMapZoom] = useState(12);
    const [mapStyle, setMapStyle] = useState<'streets' | 'satellite'>('streets');
    const [showFilters, setShowFilters] = useState(false);
    const [activeFilters, setActiveFilters] = useState({
        incidents: true,
        hospitals: true,
        police: true,
        embassies: true,
    });

    // Initialize map
    useEffect(() => {
        if (!mapContainer.current || map.current) return;

        // Check WebGL support
        const canvas = document.createElement('canvas');
        const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
        if (!gl) {
            setMapError('WebGL is not supported. Please enable hardware acceleration in your browser settings.');
            return;
        }

        try {
            mapboxgl.accessToken = MAPBOX_TOKEN;

            const initialCenter = userLocation || { lat: 48.8566, lng: 2.3522 };

            map.current = new mapboxgl.Map({
                container: mapContainer.current,
                style: 'mapbox://styles/mapbox/light-v11',
                center: [initialCenter.lng, initialCenter.lat],
                zoom: 12,
                pitch: 0,
                bearing: 0,
            });

            map.current.on('load', () => {
                setMapLoaded(true);
            });

            map.current.on('error', (e) => {
                console.error('Map error:', e);
                setMapError('Failed to load map. Please check your internet connection.');
            });

            map.current.on('move', () => {
                if (!map.current) return;
                const center = map.current.getCenter();
                setMapCenter({ lat: center.lat, lng: center.lng });
                setMapZoom(map.current.getZoom());
            });

            // Add navigation controls
            map.current.addControl(new mapboxgl.NavigationControl(), 'bottom-right');
        } catch (error) {
            console.error('Map initialization error:', error);
            setMapError('Failed to initialize map. WebGL may not be supported.');
        }

        return () => {
            map.current?.remove();
            map.current = null;
        };
    }, []);

    // Update map when user location changes
    useEffect(() => {
        if (!map.current || !userLocation || !mapLoaded) return;

        map.current.flyTo({
            center: [userLocation.lng, userLocation.lat],
            zoom: 14,
            duration: 1500,
        });
    }, [userLocation?.lat, userLocation?.lng, mapLoaded]);

    // Handle center on user
    const handleCenterOnUser = () => {
        if (!map.current || !userLocation) return;

        map.current.flyTo({
            center: [userLocation.lng, userLocation.lat],
            zoom: 15,
            duration: 1000,
        });
    };

    // Handle search result
    const handleSearchResult = (result: { lat: number; lng: number; name: string }) => {
        if (!map.current) return;

        map.current.flyTo({
            center: [result.lng, result.lat],
            zoom: 14,
            duration: 1500,
        });
    };

    // Handle style toggle
    const handleStyleToggle = () => {
        if (!map.current) return;

        const newStyle = mapStyle === 'streets' ? 'satellite' : 'streets';
        setMapStyle(newStyle);

        map.current.setStyle(
            newStyle === 'streets'
                ? 'mapbox://styles/mapbox/light-v11'
                : 'mapbox://styles/mapbox/satellite-streets-v12'
        );
    };

    // Toggle filter
    const toggleFilter = (filter: keyof typeof activeFilters) => {
        setActiveFilters(prev => ({ ...prev, [filter]: !prev[filter] }));
    };

    return (
        <div className="safety-map-container">
            {mapError ? (
                <div className="map-error">
                    <div className="map-error-icon">🗺️</div>
                    <h3>Map Unavailable</h3>
                    <p>{mapError}</p>
                    <p className="map-error-hint">
                        Try enabling hardware acceleration in Chrome: Settings → System → Use hardware acceleration
                    </p>
                    <button
                        className="btn-primary"
                        onClick={() => window.location.reload()}
                    >
                        Retry
                    </button>
                </div>
            ) : (
                <>
                    <div ref={mapContainer} className="map-container" />

                    {/* Search overlay */}
                    <MapSearch onResultSelect={handleSearchResult} />

                    {/* Safety score panel */}
                    <SafetyScorePanel center={mapCenter} zoom={mapZoom} />

                    {/* Layers (rendered conditionally) */}
                    {mapLoaded && map.current && (
                        <>
                            <SafetyZoneLayer map={map.current} visible={true} />
                            {activeFilters.incidents && <IncidentMarkerLayer map={map.current} center={mapCenter} />}
                            {(activeFilters.hospitals || activeFilters.police || activeFilters.embassies) && (
                                <POILayer map={map.current} center={mapCenter} filters={activeFilters} />
                            )}
                        </>
                    )}

                    {/* User location marker */}
                    {mapLoaded && map.current && userLocation && (
                        <UserLocationMarker
                            map={map.current}
                            location={userLocation}
                            accuracy={userLocation.accuracy}
                            heading={userLocation.heading}
                        />
                    )}

                    {/* Quick actions */}
                    <QuickActionsMenu
                        onCenterUser={handleCenterOnUser}
                        onSafetyScan={() => console.log('Safety scan')}
                        onShareLocation={() => console.log('Share location')}
                        onSOS={onSOS}
                        onToggleStyle={handleStyleToggle}
                        currentStyle={mapStyle}
                    />

                    {/* Filter controls */}
                    <div className="map-filters">
                        <button
                            className={`filter-toggle ${showFilters ? 'active' : ''}`}
                            onClick={() => setShowFilters(!showFilters)}
                        >
                            Filters
                        </button>

                        {showFilters && (
                            <div className="filter-options">
                                {Object.entries(activeFilters).map(([key, active]) => (
                                    <label key={key} className="filter-option">
                                        <input
                                            type="checkbox"
                                            checked={active}
                                            onChange={() => toggleFilter(key as keyof typeof activeFilters)}
                                        />
                                        <span>{key.charAt(0).toUpperCase() + key.slice(1)}</span>
                                    </label>
                                ))}
                            </div>
                        )}
                    </div>
                </>
            )}
        </div>
    );
}
