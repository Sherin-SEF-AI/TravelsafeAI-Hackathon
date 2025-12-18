
/**
 * External APIs Service
 * Mock integrations for Hackathon Dashboard
 */

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface WeatherData {
    city: string;
    temperature: number;
    condition: string;
    humidity: number;
    wind_speed: number;
    icon: string;
}

export interface CurrencyResult {
    from_currency: string;
    to_currency: string;
    amount: number;
    result: number;
    rate: number;
}

export interface FlightInfo {
    flight_number: string;
    status: string;
    departure: string;
    arrival: string;
    gate: string;
    terminal: string;
}

// Search Location interface (OSM)
export interface LocationResult {
    lat: string;
    lon: string;
    display_name: string;
}

export async function searchLocation(query: string): Promise<LocationResult[]> {
    const res = await fetch(`https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(query)}`);
    return res.json();
}

export const externalApis = {
    getWeather: async (city: string): Promise<WeatherData> => {
        const res = await fetch(`${API_BASE}/api/v1/external/weather?city=${encodeURIComponent(city)}`);
        return res.json();
    },

    convertCurrency: async (amount: number, from: string, to: string): Promise<CurrencyResult> => {
        const res = await fetch(`${API_BASE}/api/v1/external/currency/convert?amount=${amount}&from=${from}&to=${to}`);
        return res.json();
    },

    getFlightStatus: async (flightNumber: string): Promise<FlightInfo> => {
        const res = await fetch(`${API_BASE}/api/v1/external/flights/status?flight=${encodeURIComponent(flightNumber)}`);
        return res.json();
    },

    getTravelNews: async (_query: string) => {
        // Mock News for speed
        return [
            {
                title: "Global Travel Advisory: New Safety Protocols",
                urlToImage: "https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=500&auto=format&fit=crop&q=60",
                publishedAt: new Date().toISOString(),
                source: { name: "TravelSafe Wire" }
            },
            {
                title: "Top 10 Safe Destinations for 2025",
                urlToImage: "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=500&auto=format&fit=crop&q=60",
                publishedAt: new Date().toISOString(),
                source: { name: "Travel Magazine" }
            },
            {
                title: "Airport Security Updates You Need to Know",
                urlToImage: "https://images.unsplash.com/photo-1524592714635-d77511a4834d?w=500&auto=format&fit=crop&q=60",
                publishedAt: new Date().toISOString(),
                source: { name: "SafeFly" }
            }
        ];
    },

    searchLocation
};
