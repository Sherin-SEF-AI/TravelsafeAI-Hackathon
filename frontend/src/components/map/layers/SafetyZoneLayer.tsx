import { useEffect, useState } from 'react';
import mapboxgl from 'mapbox-gl';

interface SafetyZone {
    id: string;
    score: number;
    polygon: [number, number][];
}

interface SafetyZoneLayerProps {
    map: mapboxgl.Map;
    visible: boolean;
}

// Get color based on safety score
function getZoneColor(score: number): string {
    if (score >= 80) return '#22c55e'; // Green - Safe
    if (score >= 60) return '#eab308'; // Yellow - Caution
    if (score >= 40) return '#f97316'; // Orange - Elevated
    return '#ef4444'; // Red - High Risk
}

export function SafetyZoneLayer({ map, visible }: SafetyZoneLayerProps) {
    const [initialized, setInitialized] = useState(false);

    useEffect(() => {
        if (!map || initialized) return;

        // Wait for map style to load
        const handleStyleLoad = () => {
            // Add source for safety zones
            if (!map.getSource('safety-zones')) {
                map.addSource('safety-zones', {
                    type: 'geojson',
                    data: {
                        type: 'FeatureCollection',
                        features: [],
                    },
                });

                // Add fill layer
                map.addLayer({
                    id: 'safety-zones-fill',
                    type: 'fill',
                    source: 'safety-zones',
                    paint: {
                        'fill-color': ['get', 'color'],
                        'fill-opacity': 0.3,
                    },
                });

                // Add outline layer
                map.addLayer({
                    id: 'safety-zones-outline',
                    type: 'line',
                    source: 'safety-zones',
                    paint: {
                        'line-color': ['get', 'color'],
                        'line-width': 2,
                        'line-opacity': 0.6,
                    },
                });

                // Handle click on zone
                map.on('click', 'safety-zones-fill', (e) => {
                    if (!e.features || e.features.length === 0) return;

                    const feature = e.features[0];
                    const props = feature.properties;

                    new mapboxgl.Popup()
                        .setLngLat(e.lngLat)
                        .setHTML(`
              <div class="popup-content">
                <h3 class="popup-title">${props?.name || 'Safety Zone'}</h3>
                <p class="popup-subtitle">Safety Score: ${props?.score}/100</p>
              </div>
            `)
                        .addTo(map);
                });

                // Change cursor on hover
                map.on('mouseenter', 'safety-zones-fill', () => {
                    map.getCanvas().style.cursor = 'pointer';
                });

                map.on('mouseleave', 'safety-zones-fill', () => {
                    map.getCanvas().style.cursor = '';
                });
            }

            setInitialized(true);
        };

        if (map.isStyleLoaded()) {
            handleStyleLoad();
        } else {
            map.on('style.load', handleStyleLoad);
        }

        return () => {
            map.off('style.load', handleStyleLoad);
        };
    }, [map, initialized]);

    // Update visibility
    useEffect(() => {
        if (!map || !initialized) return;

        try {
            map.setLayoutProperty('safety-zones-fill', 'visibility', visible ? 'visible' : 'none');
            map.setLayoutProperty('safety-zones-outline', 'visibility', visible ? 'visible' : 'none');
        } catch (e) {
            // Layer might not exist yet
        }
    }, [map, visible, initialized]);

    // Load demo zones
    useEffect(() => {
        if (!map || !initialized) return;

        // Mock safety zones - would fetch from API
        const demoZones: SafetyZone[] = [
            {
                id: 'zone-1',
                score: 85,
                polygon: [
                    [2.33, 48.86], [2.35, 48.86], [2.35, 48.87], [2.33, 48.87], [2.33, 48.86]
                ],
            },
            {
                id: 'zone-2',
                score: 65,
                polygon: [
                    [2.35, 48.86], [2.37, 48.86], [2.37, 48.87], [2.35, 48.87], [2.35, 48.86]
                ],
            },
            {
                id: 'zone-3',
                score: 45,
                polygon: [
                    [2.37, 48.86], [2.39, 48.86], [2.39, 48.87], [2.37, 48.87], [2.37, 48.86]
                ],
            },
        ];

        const source = map.getSource('safety-zones') as mapboxgl.GeoJSONSource;
        if (source) {
            source.setData({
                type: 'FeatureCollection',
                features: demoZones.map(zone => ({
                    type: 'Feature' as const,
                    properties: {
                        id: zone.id,
                        score: zone.score,
                        name: `Zone ${zone.id}`,
                        color: getZoneColor(zone.score),
                    },
                    geometry: {
                        type: 'Polygon' as const,
                        coordinates: [zone.polygon],
                    },
                })),
            });
        }
    }, [map, initialized]);

    return null;
}
