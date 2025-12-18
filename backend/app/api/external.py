"""
External APIs Router
Endpoints for all integrated external services
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from app.integrations.external_apis import get_external_api_service

router = APIRouter(prefix="/external", tags=["External APIs"])


# ==================== NEWS ====================
@router.get("/news")
async def get_news(
    query: str = Query("travel safety", description="Search query"),
    country: Optional[str] = Query(None, description="Country code (e.g., US, UK)")
):
    """Get breaking news related to travel and safety"""
    service = get_external_api_service()
    result = await service.get_news(query=query, country=country)
    return result


@router.get("/news/country/{country_code}")
async def get_country_news(country_code: str):
    """Get news specific to a country"""
    service = get_external_api_service()
    result = await service.get_news(query=f"{country_code} travel safety")
    return result


# ==================== CURRENCY ====================
@router.get("/currency/rates")
async def get_exchange_rates(
    base: str = Query("USD", description="Base currency code")
):
    """Get exchange rates for a base currency"""
    service = get_external_api_service()
    result = await service.get_exchange_rate(base=base)
    return result


@router.get("/currency/convert")
async def convert_currency(
    amount: float = Query(..., description="Amount to convert"),
    from_currency: str = Query("USD", alias="from", description="Source currency"),
    to_currency: str = Query("EUR", alias="to", description="Target currency")
):
    """Convert currency amount"""
    service = get_external_api_service()
    result = await service.convert_currency(amount, from_currency, to_currency)
    return result


# ==================== WEATHER ====================
@router.get("/weather")
async def get_weather(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    days: int = Query(7, description="Forecast days (1-14)")
):
    """Get weather forecast for a location"""
    service = get_external_api_service()
    result = await service.get_weather(lat, lng, forecast_days=min(days, 14))
    return result


@router.get("/weather/{city}")
async def get_weather_by_city(city: str):
    """Get weather for a city (geocodes first, then gets weather)"""
    service = get_external_api_service()
    
    # First geocode the city
    geo = await service.geocode(city)
    if not geo.get("success") or not geo.get("results"):
        raise HTTPException(404, f"City '{city}' not found")
    
    location = geo["results"][0]
    weather = await service.get_weather(location["lat"], location["lng"])
    weather["city"] = location["name"]
    return weather


# ==================== GEOCODING ====================
@router.get("/geocode")
async def geocode(
    query: str = Query(..., description="Address or place name")
):
    """Geocode an address to coordinates"""
    service = get_external_api_service()
    result = await service.geocode(query)
    return result


@router.get("/geocode/reverse")
async def reverse_geocode(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude")
):
    """Reverse geocode coordinates to address"""
    service = get_external_api_service()
    result = await service.reverse_geocode(lat, lng)
    return result


# ==================== IP GEOLOCATION ====================
@router.get("/ip/locate")
async def get_ip_location(
    ip: Optional[str] = Query(None, description="IP address (default: your IP)")
):
    """Get location from IP address"""
    service = get_external_api_service()
    result = await service.get_ip_location(ip)
    return result


# ==================== FLIGHTS ====================
@router.get("/flights/status/{flight_number}")
async def get_flight_status(flight_number: str):
    """Get real-time flight status"""
    service = get_external_api_service()
    result = await service.get_flight_status(flight_number)
    return result


@router.get("/flights/arrivals/{airport_code}")
async def get_airport_arrivals(airport_code: str):
    """Get arrivals at an airport"""
    service = get_external_api_service()
    result = await service.get_airport_arrivals(airport_code)
    return result


@router.get("/flights/live")
async def get_live_flights(
    lat: float = Query(..., description="Center latitude"),
    lng: float = Query(..., description="Center longitude"),
    radius_km: float = Query(100, description="Search radius in km")
):
    """Get live flights in an area"""
    service = get_external_api_service()
    result = await service.get_live_flights(lat, lng, radius_km)
    return result


# ==================== COUNTRIES ====================
@router.get("/countries")
async def get_all_countries():
    """Get list of all countries"""
    service = get_external_api_service()
    result = await service.get_all_countries()
    return result


@router.get("/countries/{country_code}")
async def get_country_info(country_code: str):
    """Get detailed information about a country"""
    service = get_external_api_service()
    result = await service.get_country_info(country_code)
    return result


# ==================== COMBINED HELPERS ====================
@router.get("/destination/{country_code}")
async def get_destination_info(country_code: str):
    """Get comprehensive destination info (country + weather for capital)"""
    service = get_external_api_service()
    
    # Get country info
    country = await service.get_country_info(country_code)
    if not country.get("success"):
        raise HTTPException(404, f"Country '{country_code}' not found")
    
    # Get capital weather
    capital = country["country"].get("capital")
    weather = None
    if capital:
        geo = await service.geocode(f"{capital}, {country['country']['name']}")
        if geo.get("success") and geo.get("results"):
            loc = geo["results"][0]
            weather = await service.get_weather(loc["lat"], loc["lng"], forecast_days=5)
    
    # Get news
    news = await service.get_news(query=f"{country['country']['name']} travel", country=None)
    
    return {
        "success": True,
        "country": country["country"],
        "capital_weather": weather,
        "news": news.get("articles", [])[:5]
    }
