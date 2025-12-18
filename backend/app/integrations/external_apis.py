"""
External API Integrations for TravelSafe AI
Provides unified access to multiple travel-related APIs
"""

import httpx
import os
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ExternalAPIService:
    """Unified service for all external API integrations"""
    
    def __init__(self):
        self.newsapi_key = os.getenv("NEWSAPI_KEY", "")
        self.exchangerate_key = os.getenv("EXCHANGERATE_API_KEY", "")
        self.ipgeo_key = os.getenv("IPGEOLOCATION_API_KEY", "")
        self.aviation_key = os.getenv("AVIATIONSTACK_API_KEY", "")
        self.opensky_client = os.getenv("OPENSKY_CLIENT_ID", "")
        self.opensky_secret = os.getenv("OPENSKY_CLIENT_SECRET", "")
        self.client = httpx.AsyncClient(timeout=30.0)
    
    # ==================== NEWS API ====================
    async def get_news(
        self, 
        query: str = "travel safety", 
        country: Optional[str] = None,
        category: str = "general"
    ) -> Dict[str, Any]:
        """Get news articles from NewsAPI"""
        try:
            url = "https://newsapi.org/v2/everything" if query else "https://newsapi.org/v2/top-headlines"
            params = {
                "apiKey": self.newsapi_key,
                "q": query,
                "pageSize": 10,
                "sortBy": "publishedAt",
                "language": "en"
            }
            if country:
                params["country"] = country.lower()
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            if data.get("status") == "ok":
                return {
                    "success": True,
                    "total": data.get("totalResults", 0),
                    "articles": [
                        {
                            "title": a.get("title"),
                            "description": a.get("description"),
                            "source": a.get("source", {}).get("name"),
                            "url": a.get("url"),
                            "image": a.get("urlToImage"),
                            "published_at": a.get("publishedAt")
                        }
                        for a in data.get("articles", [])[:10]
                    ]
                }
            return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            logger.error(f"NewsAPI error: {e}")
            return {"success": False, "error": str(e)}

    # ==================== EXCHANGE RATE API ====================
    async def get_exchange_rate(
        self, 
        base: str = "USD", 
        target: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get currency exchange rates"""
        try:
            url = f"https://v6.exchangerate-api.com/v6/{self.exchangerate_key}/latest/{base.upper()}"
            response = await self.client.get(url)
            data = response.json()
            
            if data.get("result") == "success":
                rates = data.get("conversion_rates", {})
                if target:
                    return {
                        "success": True,
                        "base": base.upper(),
                        "target": target.upper(),
                        "rate": rates.get(target.upper(), 0),
                        "updated": data.get("time_last_update_utc")
                    }
                return {
                    "success": True,
                    "base": base.upper(),
                    "rates": rates,
                    "updated": data.get("time_last_update_utc")
                }
            return {"success": False, "error": "Failed to fetch rates"}
        except Exception as e:
            logger.error(f"ExchangeRate API error: {e}")
            return {"success": False, "error": str(e)}

    async def convert_currency(
        self, 
        amount: float, 
        from_currency: str, 
        to_currency: str
    ) -> Dict[str, Any]:
        """Convert currency amount"""
        rate_data = await self.get_exchange_rate(from_currency, to_currency)
        if rate_data.get("success"):
            converted = amount * rate_data["rate"]
            return {
                "success": True,
                "from": from_currency.upper(),
                "to": to_currency.upper(),
                "amount": amount,
                "converted": round(converted, 2),
                "rate": rate_data["rate"]
            }
        return rate_data

    # ==================== OPEN-METEO WEATHER API ====================
    async def get_weather(
        self, 
        lat: float, 
        lng: float,
        forecast_days: int = 7
    ) -> Dict[str, Any]:
        """Get weather forecast from Open-Meteo (no API key needed)"""
        try:
            url = "https://api.open-meteo.com/v1/forecast"
            params = {
                "latitude": lat,
                "longitude": lng,
                "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": forecast_days
            }
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            weather_codes = {
                0: "Clear", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
                45: "Foggy", 48: "Rime fog", 51: "Light drizzle", 53: "Drizzle",
                55: "Dense drizzle", 61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
                71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
                80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
                95: "Thunderstorm", 96: "Thunderstorm with hail"
            }
            
            current = data.get("current", {})
            daily = data.get("daily", {})
            
            return {
                "success": True,
                "location": {"lat": lat, "lng": lng},
                "current": {
                    "temperature": current.get("temperature_2m"),
                    "humidity": current.get("relative_humidity_2m"),
                    "wind_speed": current.get("wind_speed_10m"),
                    "condition": weather_codes.get(current.get("weather_code", 0), "Unknown")
                },
                "forecast": [
                    {
                        "date": daily.get("time", [])[i] if i < len(daily.get("time", [])) else None,
                        "temp_max": daily.get("temperature_2m_max", [])[i] if i < len(daily.get("temperature_2m_max", [])) else None,
                        "temp_min": daily.get("temperature_2m_min", [])[i] if i < len(daily.get("temperature_2m_min", [])) else None,
                        "rain_chance": daily.get("precipitation_probability_max", [])[i] if i < len(daily.get("precipitation_probability_max", [])) else None,
                        "condition": weather_codes.get(daily.get("weather_code", [])[i] if i < len(daily.get("weather_code", [])) else 0, "Unknown")
                    }
                    for i in range(min(forecast_days, len(daily.get("time", []))))
                ]
            }
        except Exception as e:
            logger.error(f"Open-Meteo error: {e}")
            return {"success": False, "error": str(e)}

    # ==================== NOMINATIM GEOCODING ====================
    async def geocode(self, query: str) -> Dict[str, Any]:
        """Geocode an address using Nominatim"""
        try:
            url = "https://nominatim.openstreetmap.org/search"
            params = {
                "q": query,
                "format": "json",
                "limit": 5,
                "addressdetails": 1
            }
            headers = {"User-Agent": "TravelSafeAI/2.0"}
            
            response = await self.client.get(url, params=params, headers=headers)
            results = response.json()
            
            return {
                "success": True,
                "results": [
                    {
                        "name": r.get("display_name"),
                        "lat": float(r.get("lat", 0)),
                        "lng": float(r.get("lon", 0)),
                        "type": r.get("type"),
                        "country": r.get("address", {}).get("country"),
                        "country_code": r.get("address", {}).get("country_code", "").upper()
                    }
                    for r in results
                ]
            }
        except Exception as e:
            logger.error(f"Nominatim error: {e}")
            return {"success": False, "error": str(e)}

    async def reverse_geocode(self, lat: float, lng: float) -> Dict[str, Any]:
        """Reverse geocode coordinates"""
        try:
            url = "https://nominatim.openstreetmap.org/reverse"
            params = {
                "lat": lat,
                "lon": lng,
                "format": "json",
                "addressdetails": 1
            }
            headers = {"User-Agent": "TravelSafeAI/2.0"}
            
            response = await self.client.get(url, params=params, headers=headers)
            data = response.json()
            
            address = data.get("address", {})
            return {
                "success": True,
                "display_name": data.get("display_name"),
                "address": {
                    "city": address.get("city") or address.get("town") or address.get("village"),
                    "state": address.get("state"),
                    "country": address.get("country"),
                    "country_code": address.get("country_code", "").upper(),
                    "postcode": address.get("postcode")
                }
            }
        except Exception as e:
            logger.error(f"Nominatim reverse error: {e}")
            return {"success": False, "error": str(e)}

    # ==================== IP GEOLOCATION ====================
    async def get_ip_location(self, ip: Optional[str] = None) -> Dict[str, Any]:
        """Get location from IP address"""
        try:
            url = "https://api.ipgeolocation.io/ipgeo"
            params = {"apiKey": self.ipgeo_key}
            if ip:
                params["ip"] = ip
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            return {
                "success": True,
                "ip": data.get("ip"),
                "country": data.get("country_name"),
                "country_code": data.get("country_code2"),
                "city": data.get("city"),
                "state": data.get("state_prov"),
                "lat": float(data.get("latitude", 0)),
                "lng": float(data.get("longitude", 0)),
                "timezone": data.get("time_zone", {}).get("name"),
                "currency": data.get("currency", {}).get("code"),
                "isp": data.get("isp")
            }
        except Exception as e:
            logger.error(f"IP Geolocation error: {e}")
            return {"success": False, "error": str(e)}

    # ==================== AVIATIONSTACK FLIGHTS ====================
    async def get_flight_status(self, flight_number: str) -> Dict[str, Any]:
        """Get real-time flight status"""
        try:
            url = "http://api.aviationstack.com/v1/flights"
            params = {
                "access_key": self.aviation_key,
                "flight_iata": flight_number.upper()
            }
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            if data.get("data"):
                flight = data["data"][0]
                return {
                    "success": True,
                    "flight": {
                        "number": flight_number.upper(),
                        "airline": flight.get("airline", {}).get("name"),
                        "status": flight.get("flight_status"),
                        "departure": {
                            "airport": flight.get("departure", {}).get("airport"),
                            "iata": flight.get("departure", {}).get("iata"),
                            "scheduled": flight.get("departure", {}).get("scheduled"),
                            "estimated": flight.get("departure", {}).get("estimated"),
                            "terminal": flight.get("departure", {}).get("terminal"),
                            "gate": flight.get("departure", {}).get("gate")
                        },
                        "arrival": {
                            "airport": flight.get("arrival", {}).get("airport"),
                            "iata": flight.get("arrival", {}).get("iata"),
                            "scheduled": flight.get("arrival", {}).get("scheduled"),
                            "estimated": flight.get("arrival", {}).get("estimated"),
                            "terminal": flight.get("arrival", {}).get("terminal"),
                            "gate": flight.get("arrival", {}).get("gate")
                        }
                    }
                }
            return {"success": False, "error": "Flight not found"}
        except Exception as e:
            logger.error(f"AviationStack error: {e}")
            return {"success": False, "error": str(e)}

    async def get_airport_arrivals(self, airport_code: str) -> Dict[str, Any]:
        """Get airport arrivals"""
        try:
            url = "http://api.aviationstack.com/v1/flights"
            params = {
                "access_key": self.aviation_key,
                "arr_iata": airport_code.upper(),
                "limit": 10
            }
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            return {
                "success": True,
                "airport": airport_code.upper(),
                "flights": [
                    {
                        "flight": f.get("flight", {}).get("iata"),
                        "airline": f.get("airline", {}).get("name"),
                        "from": f.get("departure", {}).get("airport"),
                        "scheduled": f.get("arrival", {}).get("scheduled"),
                        "status": f.get("flight_status")
                    }
                    for f in data.get("data", [])[:10]
                ]
            }
        except Exception as e:
            logger.error(f"AviationStack arrivals error: {e}")
            return {"success": False, "error": str(e)}

    # ==================== REST COUNTRIES ====================
    async def get_country_info(self, country_code: str) -> Dict[str, Any]:
        """Get detailed country information"""
        try:
            url = f"https://restcountries.com/v3.1/alpha/{country_code.upper()}"
            response = await self.client.get(url)
            data = response.json()
            
            if isinstance(data, list) and len(data) > 0:
                c = data[0]
                currencies = list(c.get("currencies", {}).values())
                languages = list(c.get("languages", {}).values())
                
                return {
                    "success": True,
                    "country": {
                        "name": c.get("name", {}).get("common"),
                        "official_name": c.get("name", {}).get("official"),
                        "code": c.get("cca2"),
                        "capital": c.get("capital", [None])[0],
                        "region": c.get("region"),
                        "subregion": c.get("subregion"),
                        "population": c.get("population"),
                        "area_km2": c.get("area"),
                        "flag_emoji": c.get("flag"),
                        "flag_url": c.get("flags", {}).get("png"),
                        "currencies": [
                            {"code": k, "name": v.get("name"), "symbol": v.get("symbol")}
                            for k, v in c.get("currencies", {}).items()
                        ],
                        "languages": languages,
                        "timezones": c.get("timezones", []),
                        "borders": c.get("borders", []),
                        "driving_side": c.get("car", {}).get("side"),
                        "calling_code": c.get("idd", {}).get("root", "") + (c.get("idd", {}).get("suffixes", [""])[0] if c.get("idd", {}).get("suffixes") else "")
                    }
                }
            return {"success": False, "error": "Country not found"}
        except Exception as e:
            logger.error(f"REST Countries error: {e}")
            return {"success": False, "error": str(e)}

    async def get_all_countries(self) -> Dict[str, Any]:
        """Get list of all countries"""
        try:
            url = "https://restcountries.com/v3.1/all?fields=name,cca2,flag,capital,region"
            response = await self.client.get(url)
            data = response.json()
            
            return {
                "success": True,
                "count": len(data),
                "countries": sorted([
                    {
                        "code": c.get("cca2"),
                        "name": c.get("name", {}).get("common"),
                        "flag": c.get("flag"),
                        "capital": c.get("capital", [None])[0],
                        "region": c.get("region")
                    }
                    for c in data
                ], key=lambda x: x["name"])
            }
        except Exception as e:
            logger.error(f"REST Countries list error: {e}")
            return {"success": False, "error": str(e)}

    # ==================== OPENSKY NETWORK ====================
    async def get_live_flights(
        self, 
        lat: float, 
        lng: float, 
        radius_km: float = 100
    ) -> Dict[str, Any]:
        """Get live flights in area from OpenSky Network"""
        try:
            # Calculate bounding box
            lat_delta = radius_km / 111.0
            lng_delta = radius_km / (111.0 * abs(cos(radians(lat))))
            
            url = "https://opensky-network.org/api/states/all"
            params = {
                "lamin": lat - lat_delta,
                "lamax": lat + lat_delta,
                "lomin": lng - lng_delta,
                "lomax": lng + lng_delta
            }
            
            auth = None
            if self.opensky_client and self.opensky_secret:
                auth = (self.opensky_client, self.opensky_secret)
            
            response = await self.client.get(url, params=params, auth=auth)
            data = response.json()
            
            states = data.get("states", []) or []
            
            return {
                "success": True,
                "timestamp": data.get("time"),
                "count": len(states),
                "flights": [
                    {
                        "icao24": s[0],
                        "callsign": (s[1] or "").strip(),
                        "country": s[2],
                        "lat": s[6],
                        "lng": s[5],
                        "altitude_m": s[7],
                        "velocity_mps": s[9],
                        "heading": s[10],
                        "on_ground": s[8]
                    }
                    for s in states[:50]  # Limit to 50
                ]
            }
        except Exception as e:
            logger.error(f"OpenSky error: {e}")
            return {"success": False, "error": str(e)}

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


# Import math functions for OpenSky
from math import cos, radians

# Singleton instance
_external_api_service: Optional[ExternalAPIService] = None

def get_external_api_service() -> ExternalAPIService:
    global _external_api_service
    if _external_api_service is None:
        _external_api_service = ExternalAPIService()
    return _external_api_service
