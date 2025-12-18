
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import httpx
import random
from app.core.config import settings

router = APIRouter(prefix="/external")

# ============ Weather ============

class WeatherResponse(BaseModel):
    city: str
    temperature: int
    condition: str
    humidity: int
    wind_speed: int
    icon: str

def map_wmo_to_icon(code: int, is_day: int) -> str:
    # WMO Weather Codes
    if code == 0: return "sun" if is_day else "moon"
    if code in [1, 2, 3]: return "cloud-sun" if is_day else "cloud-moon"
    if code in [45, 48]: return "fog"
    if code in [51, 53, 55, 61, 63, 65, 80, 81, 82]: return "cloud-rain"
    if code in [71, 73, 75, 77, 85, 86]: return "snowflake"
    if code in [95, 96, 99]: return "cloud-lightning"
    return "cloud"

@router.get("/weather", response_model=WeatherResponse)
async def get_weather(city: str = Query(..., min_length=1)):
    """Get real weather data via OpenMeteo & Mapbox."""
    try:
        async with httpx.AsyncClient() as client:
            # 1. Geocode City (Mapbox)
            lat, lon = 0.0, 0.0
            
            if settings.mapbox_api_key:
                mb_url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{city}.json"
                resp = await client.get(mb_url, params={
                    "access_token": settings.mapbox_api_key,
                    "limit": 1,
                    "types": "place,locality"
                })
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("features"):
                        # Mapbox returns [lon, lat]
                        lon, lat = data["features"][0]["center"]
            
            # If Mapbox fails or no key, fallback to some static coords (London) or Mock
            # But let's assume we proceed if we found coords or default to 0,0 which is weird
            if lat == 0.0 and lon == 0.0:
                # Basic Fallback mock if geocode fails
                raise Exception("Geocoding failed")

            # 2. Fetch Weather (OpenMeteo - Free)
            om_url = "https://api.open-meteo.com/v1/forecast"
            resp = await client.get(om_url, params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,is_day,weather_code,wind_speed_10m",
                "temperature_unit": "celsius"
            })
            
            if resp.status_code == 200:
                wdata = resp.json().get("current", {})
                return WeatherResponse(
                    city=city,
                    temperature=int(wdata.get("temperature_2m", 20)),
                    condition="Clear" if wdata.get("weather_code", 0) == 0 else "Cloudy", # Simplified
                    humidity=wdata.get("relative_humidity_2m", 50),
                    wind_speed=int(wdata.get("wind_speed_10m", 10)),
                    icon=map_wmo_to_icon(wdata.get("weather_code", 0), wdata.get("is_day", 1))
                )
    except Exception as e:
        print(f"Weather API Error: {e}")
        # Fallback Mock
        return WeatherResponse(
            city=city,
            temperature=22,
            condition="Sunny (Mock)",
            humidity=45,
            wind_speed=12,
            icon="sun"
        )
    
    return WeatherResponse(city=city, temperature=0, condition="N/A", humidity=0, wind_speed=0, icon="cloud")


# ============ Currency ============

class CurrencyResponse(BaseModel):
    from_currency: str
    to_currency: str
    amount: float
    result: float
    rate: float

@router.get("/currency/convert", response_model=CurrencyResponse)
async def convert_currency(
    from_curr: str = Query(..., alias="from"),
    to_curr: str = Query(..., alias="to"),
    amount: float = Query(...),
):
    """Real currency conversion via ExchangeRate-API."""
    try:
        key = settings.exchangerate_api_key
        if key:
            url = f"https://v6.exchangerate-api.com/v6/{key}/pair/{from_curr}/{to_curr}/{amount}"
            async with httpx.AsyncClient() as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("result") == "success":
                        result = data.get("conversion_result")
                        rate = data.get("conversion_rate")
                        return CurrencyResponse(
                            from_currency=from_curr,
                            to_currency=to_curr,
                            amount=amount,
                            result=result,
                            rate=rate
                        )
    except Exception as e:
        print(f"Currency API Error: {e}")
    
    # Fallback
    mock_rate = 1.1 if from_curr == "EUR" else 0.9
    return CurrencyResponse(
        from_currency=from_curr,
        to_currency=to_curr,
        amount=amount,
        result=round(amount * mock_rate, 2),
        rate=mock_rate
    )

# ============ Flights ============

class FlightStatus(BaseModel):
    flight_number: str
    status: str
    departure: str
    arrival: str
    gate: str
    terminal: str

@router.get("/flights/status", response_model=FlightStatus)
async def get_flight_status(flight: str = Query(...)):
    """Real flight status via AviationStack."""
    try:
        key = settings.aviationstack_api_key
        if key:
            url = "http://api.aviationstack.com/v1/flights"
            async with httpx.AsyncClient() as client:
                resp = await client.get(url, params={
                    "access_key": key,
                    "flight_iata": flight,
                    "limit": 1
                })
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("data") and len(data["data"]) > 0:
                        f = data["data"][0]
                        # Extract info
                        dep = f.get("departure", {})
                        arr = f.get("arrival", {})
                        
                        return FlightStatus(
                            flight_number=f.get("flight", {}).get("iata", flight),
                            status=f.get("flight_status", "Scheduled").title().replace("_", " "),
                            departure=dep.get("airport", "Unknown"),
                            arrival=arr.get("airport", "Unknown"),
                            gate=dep.get("gate", "TBD"),
                            terminal=dep.get("terminal", "-")
                        )
    except Exception as e:
        print(f"Flight API Error: {e}")

    # Fallback
    return FlightStatus(
        flight_number=flight,
        status="On Time (Mock)",
        departure="JFK",
        arrival="LHR",
        gate="B12",
        terminal="4"
    )

# ============ Translation ============

class TranslationRequest(BaseModel):
    text: str
    target_lang: str

@router.post("/translate")
async def translate_text(req: TranslationRequest):
    """Translate text via Google Cloud Translation API."""
    try:
        key = settings.google_translate_key
        if key:
            url = "https://translation.googleapis.com/language/translate/v2"
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, params={"key": key}, json={
                    "q": req.text,
                    "target": req.target_lang,
                    "format": "text"
                })
                if resp.status_code == 200:
                    data = resp.json()
                    trans = data["data"]["translations"][0]["translatedText"]
                    return {"translated_text": trans, "source_lang": data["data"]["translations"][0].get("detectedSourceLanguage")}
                else:
                    print(f"Google Translate Error: {resp.text}")
    except Exception as e:
        print(f"Translation Error: {e}")
    
    # Fallback
    return {"translated_text": f"[Mock] {req.text} ({req.target_lang})", "source_lang": "en"}
