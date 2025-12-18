// Type definitions for TravelSafe AI

export interface User {
    id: string;
    email: string;
    name: string;
    avatar?: string;
    preferences: UserPreferences;
    createdAt: string;
}

export interface UserPreferences {
    language: string;
    theme: 'light' | 'dark' | 'system';
    notifications: NotificationPreferences;
    travelExperience: 'beginner' | 'intermediate' | 'experienced';
}

export interface NotificationPreferences {
    pushEnabled: boolean;
    emailEnabled: boolean;
    alertTypes: Record<string, boolean>;
    quietHours?: { start: number; end: number };
}

export interface Location {
    lat: number;
    lng: number;
    accuracy?: number;
    heading?: number;
    timestamp?: number;
    city?: string;
    country?: string;
}

export interface SafetyScore {
    overall: number;
    categories: {
        crime: number;
        health: number;
        infrastructure: number;
        political: number;
        environmental: number;
    };
    riskFactors: string[];
    lastUpdated: string;
}

export interface SafetyZone {
    id: string;
    name: string;
    countryCode: string;
    score: number;
    bounds: {
        north: number;
        south: number;
        east: number;
        west: number;
    };
    polygon?: [number, number][];
}

export interface Incident {
    id: string;
    type: string;
    severity: 'low' | 'medium' | 'high' | 'critical';
    latitude: number;
    longitude: number;
    description: string;
    timestamp: string;
    source: string;
}

export interface Alert {
    id: string;
    type: 'incident' | 'advisory' | 'health' | 'weather' | 'civil_unrest' | 'travel_disruption';
    severity: 'low' | 'moderate' | 'high' | 'critical';
    title: string;
    summary: string;
    affectedArea: {
        center: Location;
        radiusKm: number;
        countryCode?: string;
    };
    createdAt: string;
    isActive: boolean;
    viewed?: boolean;
}

export interface Trip {
    id: string;
    name: string;
    destination: {
        city: string;
        country: string;
        countryCode: string;
        location: Location;
    };
    startDate: string;
    endDate: string;
    status: 'planning' | 'upcoming' | 'active' | 'completed';
    safetyScore?: number;
    activities?: TripActivity[];
}

export interface TripActivity {
    id: string;
    name: string;
    date: string;
    location?: Location;
    notes?: string;
}

export interface CulturalTopic {
    id: string;
    key: string;
    name: string;
    description: string;
    icon: string;
    severityPotential: string;
}

export interface CulturalContent {
    id: string;
    countryCode: string;
    topicKey: string;
    title: string;
    summary: string;
    content: string;
    severity: string;
    context: string;
}

export interface EmergencyPhrase {
    key: string;
    english: string;
    local: string;
    phonetic: string;
}

export interface POI {
    id: string;
    type: 'hospital' | 'clinic' | 'pharmacy' | 'embassy' | 'police' | 'safe_place';
    name: string;
    location: Location;
    hasEmergencyServices?: boolean;
    phone?: string;
    address?: string;
}

// Auth types
export interface AuthState {
    isAuthenticated: boolean;
    user: User | null;
    token: string | null;
    isLoading: boolean;
}

export interface LoginCredentials {
    email: string;
    password: string;
}

export interface RegisterData {
    email: string;
    password: string;
    name: string;
    acceptedTerms: boolean;
}

// Connection status
export type ConnectionStatus = 'online' | 'offline' | 'syncing';
