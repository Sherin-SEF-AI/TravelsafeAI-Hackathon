import { useEffect, useState } from 'react';
import mapboxgl from 'mapbox-gl';
import type { Incident } from '../../../types';

interface IncidentMarkerLayerProps {
    map: mapboxgl.Map;
    center: { lat: number; lng: number };
}

// Mock incidents - would fetch from API
const mockIncidents: Incident[] = [
    {
        id: '1',
        type: 'theft',
        severity: 'low',
        latitude: 48.8584,
        longitude: 2.2945,
        description: 'Pickpocket incident reported near Eiffel Tower',
        timestamp: new Date().toISOString(),
        source: 'User Report',
    },
    {
        id: '2',
        type: 'assault',
        severity: 'medium',
        latitude: 48.8738,
        longitude: 2.295,
        description: 'Altercation reported',
        timestamp: new Date(Date.now() - 3600000).toISOString(),
        source: 'Police Report',
    },
    {
        id: '3',
        type: 'protest',
        severity: 'high',
        latitude: 48.8606,
        longitude: 2.3376,
        description: 'Large protest gathering',
        timestamp: new Date(Date.now() - 7200000).toISOString(),
        source: 'News',
    },
];

function getMarkerColor(severity: string): string {
    switch (severity) {
        case 'critical': return '#ef4444';
        case 'high': return '#f97316';
        case 'medium': return '#eab308';
        default: return '#22c55e';
    }
}

function getTypeIcon(type: string): string {
    switch (type) {
        case 'theft': return '💰';
        case 'assault': return '⚠️';
        case 'protest': return '📢';
        case 'shooting': return '🔴';
        default: return '⚡';
    }
}

export function IncidentMarkerLayer({ map }: IncidentMarkerLayerProps) {
    const [markers, setMarkers] = useState<mapboxgl.Marker[]>([]);

    useEffect(() => {
        if (!map) return;

        // Clear existing markers
        markers.forEach(m => m.remove());

        // Create new markers
        const newMarkers = mockIncidents.map(incident => {
            // Create marker element
            const el = document.createElement('div');
            el.className = 'incident-marker';
            el.innerHTML = getTypeIcon(incident.type);
            el.style.cssText = `
        width: 32px;
        height: 32px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 16px;
        background: ${getMarkerColor(incident.severity)};
        border: 2px solid white;
        border-radius: 50%;
        cursor: pointer;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
      `;

            const marker = new mapboxgl.Marker({ element: el })
                .setLngLat([incident.longitude, incident.latitude])
                .setPopup(
                    new mapboxgl.Popup({ offset: 25 })
                        .setHTML(`
              <div class="popup-content">
                <h3 class="popup-title">${incident.type.charAt(0).toUpperCase() + incident.type.slice(1)}</h3>
                <p class="popup-subtitle">${incident.description}</p>
                <span class="popup-severity ${incident.severity}">${incident.severity}</span>
              </div>
            `)
                )
                .addTo(map);

            return marker;
        });

        setMarkers(newMarkers);

        return () => {
            newMarkers.forEach(m => m.remove());
        };
    }, [map]);

    return null;
}
