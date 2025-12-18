/**
 * TravelSafe AI - API Service
 * 
 * Centralized API client for all backend communication.
 */

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const API_VERSION = 'v1'

class ApiService {
    private baseUrl: string

    constructor() {
        this.baseUrl = `${API_URL}/api/${API_VERSION}`
    }

    private async request<T>(
        endpoint: string,
        options: RequestInit = {}
    ): Promise<T> {
        const url = `${this.baseUrl}${endpoint}`

        const config: RequestInit = {
            ...options,
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            }
        }

        const response = await fetch(url, config)

        if (!response.ok) {
            const error = await response.json().catch(() => ({}))
            throw new Error(error.detail || `API Error: ${response.status}`)
        }

        return response.json()
    }

    // ==================
    // Safety API
    // ==================

    async getSafetyScore(lat: number, lng: number, countryCode?: string) {
        const params = new URLSearchParams({ lat: String(lat), lng: String(lng) })
        if (countryCode) params.append('country_code', countryCode)
        return this.request(`/safety/score?${params}`)
    }

    async getCountrySafety(countryCode: string) {
        return this.request(`/safety/country/${countryCode}`)
    }

    async getNearbyIncidents(lat: number, lng: number, radiusKm = 50) {
        return this.request(`/safety/incidents?lat=${lat}&lng=${lng}&radius_km=${radiusKm}`)
    }

    async getSafetyZones(lat: number, lng: number, radiusKm = 10) {
        return this.request(`/safety/zones?lat=${lat}&lng=${lng}&radius_km=${radiusKm}`)
    }

    // ==================
    // Alerts API
    // ==================

    async getActiveAlerts(lat: number, lng: number, countryName?: string) {
        const params = new URLSearchParams({ lat: String(lat), lng: String(lng) })
        if (countryName) params.append('country_name', countryName)
        return this.request(`/alerts/active?${params}`)
    }

    async subscribeToAlerts(lat: number, lng: number, radiusKm = 100) {
        return this.request('/alerts/subscribe', {
            method: 'POST',
            body: JSON.stringify({ latitude: lat, longitude: lng, radius_km: radiusKm })
        })
    }

    // ==================
    // Cultural API
    // ==================

    async getCulturalGuide(countryCode: string) {
        return this.request(`/cultural/guide/${countryCode}`)
    }

    async queryCulturalAI(question: string, countryCode?: string) {
        return this.request('/cultural/query', {
            method: 'POST',
            body: JSON.stringify({ question, country_code: countryCode })
        })
    }

    async getCountries() {
        return this.request('/cultural/countries')
    }

    // ==================
    // Chat API
    // ==================

    async sendChatMessage(message: string, location?: { lat: number; lng: number }, countryCode?: string) {
        return this.request('/chat/', {
            method: 'POST',
            body: JSON.stringify({
                message,
                location,
                country_code: countryCode,
                user_id: 'web_user'
            })
        })
    }

    async getChatHistory(userId = 'web_user') {
        return this.request(`/chat/history/${userId}`)
    }

    // ==================
    // Trips API
    // ==================

    async createTrip(tripData: {
        name: string
        destination_country: string
        destination_city?: string
        start_date: string
        end_date: string
    }) {
        return this.request('/trips/', {
            method: 'POST',
            body: JSON.stringify(tripData)
        })
    }

    async getTrips() {
        return this.request('/trips/')
    }

    async getTrip(tripId: string) {
        return this.request(`/trips/${tripId}`)
    }

    async getTripSafetyBriefing(tripId: string) {
        return this.request(`/trips/${tripId}/safety-briefing`)
    }

    // ==================
    // Emergency API
    // ==================

    async getEmergencyInfo(lat: number, lng: number, countryCode?: string) {
        const params = new URLSearchParams({ lat: String(lat), lng: String(lng) })
        if (countryCode) params.append('country_code', countryCode)
        return this.request(`/emergency/info?${params}`)
    }

    async triggerPanicAlert(lat: number, lng: number, message?: string) {
        return this.request('/emergency/panic', {
            method: 'POST',
            body: JSON.stringify({
                user_id: 'web_user',
                latitude: lat,
                longitude: lng,
                message
            })
        })
    }

    async createCheckIn(scheduledAt: string, lat?: number, lng?: number) {
        return this.request('/emergency/check-in', {
            method: 'POST',
            body: JSON.stringify({
                scheduled_at: scheduledAt,
                latitude: lat,
                longitude: lng
            })
        })
    }

    async completeCheckIn(checkInId: string, lat?: number, lng?: number) {
        const params = new URLSearchParams()
        if (lat) params.append('lat', String(lat))
        if (lng) params.append('lng', String(lng))
        return this.request(`/emergency/check-in/${checkInId}/complete?${params}`, {
            method: 'POST'
        })
    }

    async getNearbyHospitals(lat: number, lng: number, radiusKm = 10) {
        return this.request(`/emergency/hospitals?lat=${lat}&lng=${lng}&radius_km=${radiusKm}`)
    }

    async getEmergencyPhrases(countryCode: string) {
        return this.request(`/emergency/phrases/${countryCode}`)
    }

    // ==================
    // Users API
    // ==================

    async register(email: string, password: string, fullName: string) {
        return this.request('/users/register', {
            method: 'POST',
            body: JSON.stringify({ email, password, full_name: fullName })
        })
    }

    async login(email: string, password: string) {
        return this.request('/users/login', {
            method: 'POST',
            body: JSON.stringify({ email, password })
        })
    }

    async getCurrentUser() {
        return this.request('/users/me')
    }

    async addEmergencyContact(contact: {
        contact_name: string
        relationship: string
        phone_number: string
        email?: string
    }) {
        return this.request('/users/emergency-contacts', {
            method: 'POST',
            body: JSON.stringify(contact)
        })
    }

    async getEmergencyContacts() {
        return this.request('/users/emergency-contacts')
    }
}

export const api = new ApiService()
