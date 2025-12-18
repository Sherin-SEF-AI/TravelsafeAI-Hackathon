import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import type { Location } from '../types';

interface LocationContextType {
    location: Location | null;
    isLoading: boolean;
    error: string | null;
    permissionStatus: PermissionState | 'unknown';
    requestPermission: () => Promise<boolean>;
    startTracking: () => void;
    stopTracking: () => void;
}

const LocationContext = createContext<LocationContextType | null>(null);

export function LocationProvider({ children }: { children: React.ReactNode }) {
    const [location, setLocation] = useState<Location | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [permissionStatus, setPermissionStatus] = useState<PermissionState | 'unknown'>('unknown');
    const [watchId, setWatchId] = useState<number | null>(null);

    // Check permission status
    useEffect(() => {
        if ('permissions' in navigator) {
            navigator.permissions.query({ name: 'geolocation' }).then((result) => {
                setPermissionStatus(result.state);

                result.addEventListener('change', () => {
                    setPermissionStatus(result.state);
                });
            });
        }
    }, []);

    // Initial location fetch - always try to get location
    useEffect(() => {
        // Always attempt to get location on startup
        getCurrentLocation();
    }, []);

    const getIPLocation = useCallback(async () => {
        try {
            const API_BASE = 'http://localhost:8000';
            const res = await fetch(`${API_BASE}/api/v1/external/ip/locate`);
            const data = await res.json();
            if (data.success && data.lat && data.lng) {
                setLocation({
                    lat: data.lat,
                    lng: data.lng,
                    city: data.city,
                    country: data.country,
                });
                setIsLoading(false);
                console.log('📍 Location from IP:', data.city, data.country);
            } else {
                // Final fallback to default
                setLocation({ lat: 28.6139, lng: 77.2090 }); // New Delhi
                setIsLoading(false);
            }
        } catch (e) {
            console.error('IP location failed:', e);
            setLocation({ lat: 28.6139, lng: 77.2090 }); // New Delhi
            setIsLoading(false);
        }
    }, []);

    const getCurrentLocation = useCallback(() => {
        if (!navigator.geolocation) {
            setError('Geolocation not supported');
            getIPLocation();
            return;
        }

        navigator.geolocation.getCurrentPosition(
            (position) => {
                setLocation({
                    lat: position.coords.latitude,
                    lng: position.coords.longitude,
                    accuracy: position.coords.accuracy,
                    heading: position.coords.heading || undefined,
                    timestamp: position.timestamp,
                });
                setIsLoading(false);
                setError(null);
                console.log('📍 Location from GPS:', position.coords.latitude, position.coords.longitude);
            },
            (err) => {
                setError(err.message);
                console.log('GPS failed, trying IP geolocation...');
                getIPLocation();
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 60000,
            }
        );
    }, [getIPLocation]);

    const requestPermission = useCallback(async (): Promise<boolean> => {
        return new Promise((resolve) => {
            navigator.geolocation.getCurrentPosition(
                (position) => {
                    setLocation({
                        lat: position.coords.latitude,
                        lng: position.coords.longitude,
                        accuracy: position.coords.accuracy,
                    });
                    setPermissionStatus('granted');
                    resolve(true);
                },
                () => {
                    setPermissionStatus('denied');
                    resolve(false);
                }
            );
        });
    }, []);

    const startTracking = useCallback(() => {
        if (!navigator.geolocation || watchId !== null) return;

        const id = navigator.geolocation.watchPosition(
            (position) => {
                setLocation({
                    lat: position.coords.latitude,
                    lng: position.coords.longitude,
                    accuracy: position.coords.accuracy,
                    heading: position.coords.heading || undefined,
                    timestamp: position.timestamp,
                });
            },
            (err) => {
                setError(err.message);
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 5000,
            }
        );

        setWatchId(id);
    }, [watchId]);

    const stopTracking = useCallback(() => {
        if (watchId !== null) {
            navigator.geolocation.clearWatch(watchId);
            setWatchId(null);
        }
    }, [watchId]);

    return (
        <LocationContext.Provider
            value={{
                location,
                isLoading,
                error,
                permissionStatus,
                requestPermission,
                startTracking,
                stopTracking,
            }}
        >
            {children}
        </LocationContext.Provider>
    );
}

export function useLocation() {
    const context = useContext(LocationContext);
    if (!context) {
        throw new Error('useLocation must be used within LocationProvider');
    }
    return context;
}
