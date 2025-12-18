import { useRef, useEffect, useState } from 'react'
import mapboxgl from 'mapbox-gl'
import 'mapbox-gl/dist/mapbox-gl.css'
import './MapView.css'

// Set Mapbox token from environment
mapboxgl.accessToken = import.meta.env.VITE_MAPBOX_TOKEN || ''

interface MapViewProps {
    center?: [number, number]
    zoom?: number
    onLocationChange?: (lat: number, lng: number) => void
    safetyZones?: Array<{
        id: string
        coordinates: [number, number]
        risk_level: string
        radius: number
    }>
    alerts?: Array<{
        id: string
        coordinates: [number, number]
        type: string
        severity: string
        title: string
    }>
}

export default function MapView({
    center = [2.3522, 48.8566], // Paris default
    zoom = 12,
    onLocationChange,
    safetyZones = [],
    alerts = []
}: MapViewProps) {
    const mapContainer = useRef<HTMLDivElement>(null)
    const map = useRef<mapboxgl.Map | null>(null)
    const [mapLoaded, setMapLoaded] = useState(false)
    const [userLocation, setUserLocation] = useState<[number, number] | null>(null)

    // Initialize map
    useEffect(() => {
        if (map.current || !mapContainer.current) return

        map.current = new mapboxgl.Map({
            container: mapContainer.current,
            style: 'mapbox://styles/mapbox/dark-v11',
            center: center,
            zoom: zoom
        })

        // Add navigation controls
        map.current.addControl(new mapboxgl.NavigationControl(), 'top-right')

        // Add geolocate control
        const geolocate = new mapboxgl.GeolocateControl({
            positionOptions: {
                enableHighAccuracy: true
            },
            trackUserLocation: true,
            showUserHeading: true
        })

        map.current.addControl(geolocate, 'top-right')

        map.current.on('load', () => {
            setMapLoaded(true)

            // Add safety zone source and layer
            if (map.current) {
                map.current.addSource('safety-zones', {
                    type: 'geojson',
                    data: {
                        type: 'FeatureCollection',
                        features: []
                    }
                })

                map.current.addLayer({
                    id: 'safety-zones-fill',
                    type: 'fill',
                    source: 'safety-zones',
                    paint: {
                        'fill-color': [
                            'match',
                            ['get', 'risk_level'],
                            'low', '#22c55e',
                            'moderate', '#eab308',
                            'high', '#f97316',
                            'critical', '#ef4444',
                            '#3b82f6'
                        ],
                        'fill-opacity': 0.3
                    }
                })

                map.current.addLayer({
                    id: 'safety-zones-outline',
                    type: 'line',
                    source: 'safety-zones',
                    paint: {
                        'line-color': [
                            'match',
                            ['get', 'risk_level'],
                            'low', '#22c55e',
                            'moderate', '#eab308',
                            'high', '#f97316',
                            'critical', '#ef4444',
                            '#3b82f6'
                        ],
                        'line-width': 2
                    }
                })

                // Add alerts source
                map.current.addSource('alerts', {
                    type: 'geojson',
                    data: {
                        type: 'FeatureCollection',
                        features: []
                    }
                })

                map.current.addLayer({
                    id: 'alerts-points',
                    type: 'circle',
                    source: 'alerts',
                    paint: {
                        'circle-radius': 10,
                        'circle-color': [
                            'match',
                            ['get', 'severity'],
                            'critical', '#ef4444',
                            'warning', '#f97316',
                            'advisory', '#eab308',
                            '#3b82f6'
                        ],
                        'circle-stroke-width': 2,
                        'circle-stroke-color': '#ffffff'
                    }
                })
            }
        })

        // Handle map click
        map.current.on('click', (e) => {
            if (onLocationChange) {
                onLocationChange(e.lngLat.lat, e.lngLat.lng)
            }
        })

        // Get user location
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(
                (position) => {
                    setUserLocation([position.coords.longitude, position.coords.latitude])
                },
                () => {
                    console.log('Geolocation permission denied')
                }
            )
        }

        return () => {
            if (map.current) {
                map.current.remove()
                map.current = null
            }
        }
    }, [])

    // Update center when prop changes
    useEffect(() => {
        if (map.current && center) {
            map.current.flyTo({
                center: center,
                zoom: zoom,
                essential: true
            })
        }
    }, [center, zoom])

    // Update safety zones
    useEffect(() => {
        if (!map.current || !mapLoaded) return

        const source = map.current.getSource('safety-zones') as mapboxgl.GeoJSONSource
        if (source) {
            const features = safetyZones.map(zone => ({
                type: 'Feature' as const,
                properties: {
                    id: zone.id,
                    risk_level: zone.risk_level
                },
                geometry: {
                    type: 'Point' as const,
                    coordinates: zone.coordinates
                }
            }))

            source.setData({
                type: 'FeatureCollection',
                features: features
            })
        }
    }, [safetyZones, mapLoaded])

    // Update alerts
    useEffect(() => {
        if (!map.current || !mapLoaded) return

        const source = map.current.getSource('alerts') as mapboxgl.GeoJSONSource
        if (source) {
            const features = alerts.map(alert => ({
                type: 'Feature' as const,
                properties: {
                    id: alert.id,
                    type: alert.type,
                    severity: alert.severity,
                    title: alert.title
                },
                geometry: {
                    type: 'Point' as const,
                    coordinates: alert.coordinates
                }
            }))

            source.setData({
                type: 'FeatureCollection',
                features: features
            })
        }
    }, [alerts, mapLoaded])

    return (
        <div className="map-container">
            <div ref={mapContainer} className="map" />
            {userLocation && (
                <div className="map-info">
                    <span>📍 Your location detected</span>
                </div>
            )}
        </div>
    )
}
