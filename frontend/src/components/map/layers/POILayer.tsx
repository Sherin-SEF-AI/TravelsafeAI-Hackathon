import { useEffect, useState } from 'react';
import mapboxgl from 'mapbox-gl';
import type { POI } from '../../../types';

interface POILayerProps {
    map: mapboxgl.Map;
    center: { lat: number; lng: number };
    filters: {
        hospitals: boolean;
        police: boolean;
        embassies: boolean;
    };
}

// Mock POIs - would fetch from API
const mockPOIs: POI[] = [
    {
        id: 'h1',
        type: 'hospital',
        name: 'Hôpital Européen Georges-Pompidou',
        location: { lat: 48.8395, lng: 2.2714 },
        hasEmergencyServices: true,
        phone: '+33 1 56 09 20 00',
    },
    {
        id: 'p1',
        type: 'police',
        name: 'Commissariat du 1er',
        location: { lat: 48.8607, lng: 2.3472 },
        phone: '17',
    },
    {
        id: 'e1',
        type: 'embassy',
        name: 'U.S. Embassy Paris',
        location: { lat: 48.8665, lng: 2.3129 },
        phone: '+33 1 43 12 22 22',
        address: '2 Avenue Gabriel, 75008 Paris',
    },
    {
        id: 'h2',
        type: 'clinic',
        name: 'Clinique de Paris',
        location: { lat: 48.8750, lng: 2.3400 },
        hasEmergencyServices: false,
    },
];

function getPOIIcon(type: string, hasEmergency?: boolean): string {
    switch (type) {
        case 'hospital': return hasEmergency ? '🏥' : '🏨';
        case 'clinic': return '⚕️';
        case 'pharmacy': return '💊';
        case 'police': return '👮';
        case 'embassy': return '🏛️';
        default: return '📍';
    }
}

function getPOIColor(type: string, hasEmergency?: boolean): string {
    switch (type) {
        case 'hospital':
        case 'clinic':
            return hasEmergency ? '#22c55e' : '#3b82f6';
        case 'pharmacy': return '#8b5cf6';
        case 'police': return '#1d4ed8';
        case 'embassy': return '#f59e0b';
        default: return '#6b7280';
    }
}

export function POILayer({ map, filters }: POILayerProps) {
    const [markers, setMarkers] = useState<mapboxgl.Marker[]>([]);

    useEffect(() => {
        if (!map) return;

        // Clear existing markers
        markers.forEach(m => m.remove());

        // Filter POIs based on active filters
        const filteredPOIs = mockPOIs.filter(poi => {
            if (poi.type === 'hospital' || poi.type === 'clinic' || poi.type === 'pharmacy') {
                return filters.hospitals;
            }
            if (poi.type === 'police') return filters.police;
            if (poi.type === 'embassy') return filters.embassies;
            return true;
        });

        // Create new markers
        const newMarkers = filteredPOIs.map(poi => {
            const el = document.createElement('div');
            el.innerHTML = getPOIIcon(poi.type, poi.hasEmergencyServices);
            el.style.cssText = `
        width: 36px;
        height: 36px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        background: ${getPOIColor(poi.type, poi.hasEmergencyServices)};
        border: 2px solid white;
        border-radius: 8px;
        cursor: pointer;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
      `;

            const marker = new mapboxgl.Marker({ element: el })
                .setLngLat([poi.location.lng, poi.location.lat])
                .setPopup(
                    new mapboxgl.Popup({ offset: 25 })
                        .setHTML(`
              <div class="popup-content">
                <h3 class="popup-title">${poi.name}</h3>
                ${poi.address ? `<p class="popup-subtitle">${poi.address}</p>` : ''}
                ${poi.phone ? `<p class="popup-subtitle">📞 ${poi.phone}</p>` : ''}
                ${poi.hasEmergencyServices ? '<span class="popup-severity low">Emergency Services</span>' : ''}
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
    }, [map, filters.hospitals, filters.police, filters.embassies]);

    return null;
}
