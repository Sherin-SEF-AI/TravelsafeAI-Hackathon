/**
 * TravelSafe AI - Custom Hooks
 * 
 * React hooks for data fetching and state management.
 */

import { useEffect, useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { useAppStore } from '../stores/appStore'

/**
 * Hook for user geolocation with tracking
 */
export function useGeolocation() {
    const { userLocation, setUserLocation } = useAppStore()
    const [error, setError] = useState<string | null>(null)
    const [loading, setLoading] = useState(false)

    const getCurrentPosition = useCallback(() => {
        if (!navigator.geolocation) {
            setError('Geolocation is not supported')
            return
        }

        setLoading(true)
        navigator.geolocation.getCurrentPosition(
            (position) => {
                setUserLocation({
                    lat: position.coords.latitude,
                    lng: position.coords.longitude,
                    accuracy: position.coords.accuracy,
                    timestamp: Date.now()
                })
                setLoading(false)
                setError(null)
            },
            (err) => {
                setError(err.message)
                setLoading(false)
            },
            { enableHighAccuracy: true, timeout: 10000 }
        )
    }, [setUserLocation])

    useEffect(() => {
        getCurrentPosition()
    }, [getCurrentPosition])

    return { userLocation, error, loading, refresh: getCurrentPosition }
}

/**
 * Hook for safety score data
 */
export function useSafetyScore(lat?: number, lng?: number) {
    const { setCurrentSafetyScore } = useAppStore()

    const query = useQuery({
        queryKey: ['safetyScore', lat, lng],
        queryFn: () => api.getSafetyScore(lat!, lng!),
        enabled: !!lat && !!lng,
        staleTime: 5 * 60 * 1000, // 5 minutes
        refetchOnWindowFocus: false
    })

    useEffect(() => {
        if (query.data) {
            setCurrentSafetyScore(query.data as any)
        }
    }, [query.data, setCurrentSafetyScore])

    return query
}

/**
 * Hook for active alerts
 */
export function useAlerts(lat?: number, lng?: number, countryName?: string) {
    const { setAlerts } = useAppStore()

    const query = useQuery({
        queryKey: ['alerts', lat, lng, countryName],
        queryFn: () => api.getActiveAlerts(lat!, lng!, countryName),
        enabled: !!lat && !!lng,
        staleTime: 2 * 60 * 1000, // 2 minutes
        refetchInterval: 5 * 60 * 1000 // Refetch every 5 minutes
    })

    useEffect(() => {
        if (query.data) {
            setAlerts(query.data as any)
        }
    }, [query.data, setAlerts])

    return query
}

/**
 * Hook for cultural guide
 */
export function useCulturalGuide(countryCode?: string) {
    return useQuery({
        queryKey: ['cultural', countryCode],
        queryFn: () => api.getCulturalGuide(countryCode!),
        enabled: !!countryCode,
        staleTime: 30 * 60 * 1000 // 30 minutes
    })
}

/**
 * Hook for emergency info
 */
export function useEmergencyInfo(lat?: number, lng?: number, countryCode?: string) {
    return useQuery({
        queryKey: ['emergency', lat, lng, countryCode],
        queryFn: () => api.getEmergencyInfo(lat!, lng!, countryCode),
        enabled: !!lat && !!lng,
        staleTime: 10 * 60 * 1000
    })
}

/**
 * Hook for trips
 */
export function useTrips() {
    const { setTrips } = useAppStore()

    const query = useQuery({
        queryKey: ['trips'],
        queryFn: () => api.getTrips(),
        staleTime: 5 * 60 * 1000
    })

    useEffect(() => {
        if (query.data) {
            setTrips(query.data as any)
        }
    }, [query.data, setTrips])

    return query
}

/**
 * Hook for creating trips
 */
export function useCreateTrip() {
    const queryClient = useQueryClient()
    const { addTrip } = useAppStore()

    return useMutation({
        mutationFn: (tripData: {
            name: string
            destination_country: string
            destination_city?: string
            start_date: string
            end_date: string
        }) => api.createTrip(tripData),
        onSuccess: (data) => {
            addTrip(data as any)
            queryClient.invalidateQueries({ queryKey: ['trips'] })
        }
    })
}

/**
 * Hook for chat
 */
export function useChat() {
    const [messages, setMessages] = useState<Array<{
        id: string
        role: 'user' | 'assistant'
        content: string
        timestamp: Date
    }>>([])

    const mutation = useMutation({
        mutationFn: (params: { message: string; location?: { lat: number; lng: number } }) =>
            api.sendChatMessage(params.message, params.location),
        onSuccess: (data: any) => {
            setMessages(prev => [...prev, {
                id: `assistant-${Date.now()}`,
                role: 'assistant',
                content: data.response,
                timestamp: new Date()
            }])
        }
    })

    const sendMessage = useCallback((message: string, location?: { lat: number; lng: number }) => {
        setMessages(prev => [...prev, {
            id: `user-${Date.now()}`,
            role: 'user',
            content: message,
            timestamp: new Date()
        }])
        mutation.mutate({ message, location })
    }, [mutation])

    return {
        messages,
        sendMessage,
        isLoading: mutation.isPending,
        error: mutation.error
    }
}

/**
 * Hook for panic alert
 */
export function usePanicAlert() {
    return useMutation({
        mutationFn: (params: { lat: number; lng: number; message?: string }) =>
            api.triggerPanicAlert(params.lat, params.lng, params.message)
    })
}
