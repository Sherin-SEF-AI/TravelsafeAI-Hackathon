/**
 * TravelSafe AI - Global Application Store
 * 
 * Zustand store for client-side state management.
 */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface UserLocation {
    lat: number
    lng: number
    accuracy?: number
    timestamp?: number
}

interface SafetyScore {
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
}

interface Alert {
    id: string
    type: string
    severity: string
    title: string
    description: string
    timestamp: string
}

interface Trip {
    id: string
    name: string
    destination_country: string
    destination_city?: string
    start_date: string
    end_date: string
    status: string
}

interface AppState {
    // User location
    userLocation: UserLocation | null
    setUserLocation: (location: UserLocation | null) => void

    // Current safety data
    currentSafetyScore: SafetyScore | null
    setCurrentSafetyScore: (score: SafetyScore | null) => void

    // Active alerts
    alerts: Alert[]
    setAlerts: (alerts: Alert[]) => void
    addAlert: (alert: Alert) => void
    dismissAlert: (id: string) => void

    // Trips
    trips: Trip[]
    setTrips: (trips: Trip[]) => void
    addTrip: (trip: Trip) => void
    updateTrip: (id: string, updates: Partial<Trip>) => void

    // Selected destination for analysis
    selectedDestination: { lat: number; lng: number; name: string } | null
    setSelectedDestination: (dest: { lat: number; lng: number; name: string } | null) => void

    // App settings
    settings: {
        theme: 'dark' | 'light'
        units: 'metric' | 'imperial'
        language: string
        notifications: boolean
    }
    updateSettings: (settings: Partial<AppState['settings']>) => void

    // UI state
    isSidebarOpen: boolean
    toggleSidebar: () => void
    isLoading: boolean
    setIsLoading: (loading: boolean) => void
}

export const useAppStore = create<AppState>()(
    persist(
        (set) => ({
            // User location
            userLocation: null,
            setUserLocation: (location) => set({ userLocation: location }),

            // Current safety data
            currentSafetyScore: null,
            setCurrentSafetyScore: (score) => set({ currentSafetyScore: score }),

            // Alerts
            alerts: [],
            setAlerts: (alerts) => set({ alerts }),
            addAlert: (alert) => set((state) => ({
                alerts: [alert, ...state.alerts].slice(0, 50)
            })),
            dismissAlert: (id) => set((state) => ({
                alerts: state.alerts.filter(a => a.id !== id)
            })),

            // Trips
            trips: [],
            setTrips: (trips) => set({ trips }),
            addTrip: (trip) => set((state) => ({
                trips: [...state.trips, trip]
            })),
            updateTrip: (id, updates) => set((state) => ({
                trips: state.trips.map(t => t.id === id ? { ...t, ...updates } : t)
            })),

            // Selected destination
            selectedDestination: null,
            setSelectedDestination: (dest) => set({ selectedDestination: dest }),

            // Settings
            settings: {
                theme: 'dark',
                units: 'metric',
                language: 'en',
                notifications: true
            },
            updateSettings: (newSettings) => set((state) => ({
                settings: { ...state.settings, ...newSettings }
            })),

            // UI state
            isSidebarOpen: true,
            toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
            isLoading: false,
            setIsLoading: (loading) => set({ isLoading: loading })
        }),
        {
            name: 'travelsafe-storage',
            partialize: (state) => ({
                settings: state.settings,
                trips: state.trips
            })
        }
    )
)
