"""
TravelSafe AI - Safety Scoring Engine

Multi-factor safety scoring system with temporal awareness and personal risk adjustments.
Aggregates data from government advisories, crime data, health intelligence, and more.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from dataclasses import dataclass
import math
import httpx
import logging

logger = logging.getLogger(__name__)


# Country safety data (comprehensive baseline)
COUNTRY_SAFETY_DATA = {
    "US": {
        "name": "United States",
        "base_score": 75,
        "advisory_level": 2,
        "crime": {"violent": 35, "petty": 45, "scam": 40},
        "health": {"disease": 15, "healthcare": 90},
        "political": 25,
        "infrastructure": 85,
        "natural_disaster": 35,
        "emergency_numbers": {"police": "911", "ambulance": "911", "fire": "911"}
    },
    "GB": {
        "name": "United Kingdom",
        "base_score": 80,
        "advisory_level": 1,
        "crime": {"violent": 25, "petty": 40, "scam": 35},
        "health": {"disease": 10, "healthcare": 85},
        "political": 20,
        "infrastructure": 85,
        "natural_disaster": 15,
        "emergency_numbers": {"police": "999", "ambulance": "999", "fire": "999"}
    },
    "JP": {
        "name": "Japan",
        "base_score": 92,
        "advisory_level": 1,
        "crime": {"violent": 10, "petty": 15, "scam": 20},
        "health": {"disease": 8, "healthcare": 95},
        "political": 10,
        "infrastructure": 95,
        "natural_disaster": 45,
        "emergency_numbers": {"police": "110", "ambulance": "119", "fire": "119"}
    },
    "FR": {
        "name": "France",
        "base_score": 78,
        "advisory_level": 2,
        "crime": {"violent": 28, "petty": 50, "scam": 45},
        "health": {"disease": 12, "healthcare": 88},
        "political": 30,
        "infrastructure": 82,
        "natural_disaster": 20,
        "emergency_numbers": {"police": "17", "ambulance": "15", "fire": "18"}
    },
    "DE": {
        "name": "Germany",
        "base_score": 85,
        "advisory_level": 1,
        "crime": {"violent": 20, "petty": 35, "scam": 30},
        "health": {"disease": 10, "healthcare": 90},
        "political": 18,
        "infrastructure": 90,
        "natural_disaster": 15,
        "emergency_numbers": {"police": "110", "ambulance": "112", "fire": "112"}
    },
    "TH": {
        "name": "Thailand",
        "base_score": 68,
        "advisory_level": 2,
        "crime": {"violent": 35, "petty": 55, "scam": 65},
        "health": {"disease": 40, "healthcare": 70},
        "political": 40,
        "infrastructure": 65,
        "natural_disaster": 35,
        "emergency_numbers": {"police": "191", "ambulance": "1669", "fire": "199"}
    },
    "MX": {
        "name": "Mexico",
        "base_score": 55,
        "advisory_level": 3,
        "crime": {"violent": 60, "petty": 55, "scam": 50},
        "health": {"disease": 35, "healthcare": 65},
        "political": 45,
        "infrastructure": 60,
        "natural_disaster": 40,
        "emergency_numbers": {"police": "911", "ambulance": "911", "fire": "911"}
    },
    "BR": {
        "name": "Brazil",
        "base_score": 50,
        "advisory_level": 3,
        "crime": {"violent": 65, "petty": 70, "scam": 55},
        "health": {"disease": 40, "healthcare": 60},
        "political": 40,
        "infrastructure": 55,
        "natural_disaster": 30,
        "emergency_numbers": {"police": "190", "ambulance": "192", "fire": "193"}
    },
    "IN": {
        "name": "India",
        "base_score": 58,
        "advisory_level": 2,
        "crime": {"violent": 40, "petty": 60, "scam": 70},
        "health": {"disease": 50, "healthcare": 55},
        "political": 35,
        "infrastructure": 50,
        "natural_disaster": 45,
        "emergency_numbers": {"police": "100", "ambulance": "102", "fire": "101"}
    },
    "AE": {
        "name": "United Arab Emirates",
        "base_score": 88,
        "advisory_level": 1,
        "crime": {"violent": 8, "petty": 15, "scam": 25},
        "health": {"disease": 10, "healthcare": 85},
        "political": 15,
        "infrastructure": 92,
        "natural_disaster": 12,
        "emergency_numbers": {"police": "999", "ambulance": "998", "fire": "997"}
    },
    "EG": {
        "name": "Egypt",
        "base_score": 52,
        "advisory_level": 3,
        "crime": {"violent": 45, "petty": 55, "scam": 70},
        "health": {"disease": 45, "healthcare": 50},
        "political": 55,
        "infrastructure": 45,
        "natural_disaster": 20,
        "emergency_numbers": {"police": "122", "ambulance": "123", "fire": "180"}
    },
    "ZA": {
        "name": "South Africa",
        "base_score": 45,
        "advisory_level": 3,
        "crime": {"violent": 75, "petty": 70, "scam": 55},
        "health": {"disease": 50, "healthcare": 55},
        "political": 40,
        "infrastructure": 60,
        "natural_disaster": 25,
        "emergency_numbers": {"police": "10111", "ambulance": "10177", "fire": "10177"}
    },
    "AU": {
        "name": "Australia",
        "base_score": 88,
        "advisory_level": 1,
        "crime": {"violent": 18, "petty": 30, "scam": 28},
        "health": {"disease": 10, "healthcare": 92},
        "political": 12,
        "infrastructure": 88,
        "natural_disaster": 40,
        "emergency_numbers": {"police": "000", "ambulance": "000", "fire": "000"}
    },
    "IT": {
        "name": "Italy",
        "base_score": 76,
        "advisory_level": 2,
        "crime": {"violent": 22, "petty": 55, "scam": 50},
        "health": {"disease": 12, "healthcare": 85},
        "political": 25,
        "infrastructure": 75,
        "natural_disaster": 35,
        "emergency_numbers": {"police": "113", "ambulance": "118", "fire": "115"}
    },
    "ES": {
        "name": "Spain",
        "base_score": 78,
        "advisory_level": 2,
        "crime": {"violent": 20, "petty": 55, "scam": 45},
        "health": {"disease": 10, "healthcare": 88},
        "political": 22,
        "infrastructure": 82,
        "natural_disaster": 20,
        "emergency_numbers": {"police": "091", "ambulance": "061", "fire": "080"}
    },
    "SA": {
        "name": "Saudi Arabia",
        "base_score": 72,
        "advisory_level": 2,
        "crime": {"violent": 15, "petty": 20, "scam": 30},
        "health": {"disease": 18, "healthcare": 80},
        "political": 35,
        "infrastructure": 85,
        "natural_disaster": 15,
        "emergency_numbers": {"police": "999", "ambulance": "997", "fire": "998"}
    },
    "CN": {
        "name": "China",
        "base_score": 72,
        "advisory_level": 2,
        "crime": {"violent": 15, "petty": 35, "scam": 55},
        "health": {"disease": 35, "healthcare": 75},
        "political": 45,
        "infrastructure": 85,
        "natural_disaster": 35,
        "emergency_numbers": {"police": "110", "ambulance": "120", "fire": "119"}
    },
    "RU": {
        "name": "Russia",
        "base_score": 48,
        "advisory_level": 4,
        "crime": {"violent": 45, "petty": 50, "scam": 55},
        "health": {"disease": 30, "healthcare": 65},
        "political": 70,
        "infrastructure": 70,
        "natural_disaster": 25,
        "emergency_numbers": {"police": "102", "ambulance": "103", "fire": "101"}
    },
    "KR": {
        "name": "South Korea",
        "base_score": 88,
        "advisory_level": 1,
        "crime": {"violent": 12, "petty": 18, "scam": 25},
        "health": {"disease": 12, "healthcare": 92},
        "political": 20,
        "infrastructure": 92,
        "natural_disaster": 25,
        "emergency_numbers": {"police": "112", "ambulance": "119", "fire": "119"}
    },
    "SG": {
        "name": "Singapore",
        "base_score": 94,
        "advisory_level": 1,
        "crime": {"violent": 5, "petty": 10, "scam": 20},
        "health": {"disease": 8, "healthcare": 95},
        "political": 8,
        "infrastructure": 98,
        "natural_disaster": 10,
        "emergency_numbers": {"police": "999", "ambulance": "995", "fire": "995"}
    },
}

# City-specific adjustments
CITY_ADJUSTMENTS = {
    "new york": {"country": "US", "adjustment": -5, "petty_crime_boost": 15},
    "los angeles": {"country": "US", "adjustment": -8, "petty_crime_boost": 10},
    "chicago": {"country": "US", "adjustment": -12, "violent_crime_boost": 15},
    "london": {"country": "GB", "adjustment": -3, "petty_crime_boost": 10},
    "paris": {"country": "FR", "adjustment": -5, "petty_crime_boost": 15},
    "tokyo": {"country": "JP", "adjustment": 2, "scam_reduction": 10},
    "bangkok": {"country": "TH", "adjustment": -3, "scam_boost": 15},
    "mexico city": {"country": "MX", "adjustment": -10, "violent_crime_boost": 10},
    "rio de janeiro": {"country": "BR", "adjustment": -15, "violent_crime_boost": 20},
    "mumbai": {"country": "IN", "adjustment": -5, "scam_boost": 10},
    "delhi": {"country": "IN", "adjustment": -8, "scam_boost": 15},
    "dubai": {"country": "AE", "adjustment": 3, "scam_reduction": 5},
    "cairo": {"country": "EG", "adjustment": -8, "scam_boost": 15},
    "johannesburg": {"country": "ZA", "adjustment": -15, "violent_crime_boost": 20},
    "cape town": {"country": "ZA", "adjustment": -10, "violent_crime_boost": 15},
    "rome": {"country": "IT", "adjustment": -5, "petty_crime_boost": 15},
    "barcelona": {"country": "ES", "adjustment": -5, "petty_crime_boost": 20},
    "berlin": {"country": "DE", "adjustment": 0, "petty_crime_boost": 5},
}


@dataclass
class SafetyScore:
    """Safety score result."""
    overall: int
    risk_level: str
    categories: Dict[str, int]
    factors: List[Dict[str, Any]]
    temporal: Optional[Dict[str, Any]] = None


class SafetyEngine:
    """
    Multi-factor safety scoring engine.
    
    Aggregates data from multiple sources to provide contextual,
    granular safety assessments.
    """
    
    def __init__(self):
        self.http_client = httpx.AsyncClient(timeout=30.0)
    
    async def get_safety_score(
        self,
        latitude: float,
        longitude: float,
        country_code: Optional[str] = None,
        city: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive safety score for a location.
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            country_code: ISO country code (optional, will be geocoded)
            city: City name (optional)
        
        Returns:
            Complete safety score with category breakdowns
        """
        # Determine country if not provided
        if not country_code:
            country_code = await self._reverse_geocode(latitude, longitude)
        
        country_code = country_code.upper() if country_code else "US"
        
        # Get base country data
        country_data = COUNTRY_SAFETY_DATA.get(country_code, COUNTRY_SAFETY_DATA["US"])
        
        # Calculate base score
        base_score = country_data["base_score"]
        
        # Apply city adjustments if applicable
        city_adjustment = 0
        if city:
            city_lower = city.lower()
            if city_lower in CITY_ADJUSTMENTS:
                city_adj = CITY_ADJUSTMENTS[city_lower]
                city_adjustment = city_adj.get("adjustment", 0)
        
        # Calculate category scores
        crime_data = country_data["crime"]
        crime_score = 100 - (crime_data["violent"] * 0.5 + crime_data["petty"] * 0.3 + crime_data["scam"] * 0.2)
        
        health_data = country_data["health"]
        health_score = (100 - health_data["disease"]) * 0.4 + health_data["healthcare"] * 0.6
        
        political_score = 100 - country_data["political"]
        infrastructure_score = country_data["infrastructure"]
        disaster_score = 100 - country_data["natural_disaster"]
        
        # Calculate temporal adjustments
        temporal = self._get_temporal_adjustment(latitude, longitude)
        temporal_modifier = temporal.get("modifier", 0)
        
        # Calculate overall score
        overall_score = int(
            base_score * 0.4 +
            crime_score * 0.25 +
            health_score * 0.15 +
            political_score * 0.1 +
            disaster_score * 0.1 +
            city_adjustment +
            temporal_modifier
        )
        overall_score = max(0, min(100, overall_score))
        
        # Determine risk level
        risk_level = self._get_risk_level(overall_score)
        
        # Build factors list (top contributing factors)
        factors = self._build_factors(country_data, city, temporal)
        
        return {
            "location": city or f"{latitude:.4f}, {longitude:.4f}",
            "country": country_data["name"],
            "latitude": latitude,
            "longitude": longitude,
            "overall_score": overall_score,
            "risk_level": risk_level,
            "scores": {
                "crime": int(crime_score),
                "health": int(health_score),
                "political_stability": int(political_score),
                "infrastructure": int(infrastructure_score),
                "natural_disaster": int(disaster_score)
            },
            "factors": factors,
            "temporal_adjustment": temporal,
            "last_updated": datetime.now(timezone.utc)
        }
    
    async def get_country_score(self, country_code: str) -> Dict[str, Any]:
        """Get safety score for an entire country."""
        country_code = country_code.upper()
        
        if country_code not in COUNTRY_SAFETY_DATA:
            raise ValueError(f"Country not found: {country_code}")
        
        country_data = COUNTRY_SAFETY_DATA[country_code]
        
        # Use centroid coordinates (approximate)
        country_centroids = {
            "US": (39.8283, -98.5795),
            "GB": (55.3781, -3.4360),
            "JP": (36.2048, 138.2529),
            "FR": (46.2276, 2.2137),
            "DE": (51.1657, 10.4515),
            "TH": (15.8700, 100.9925),
            "MX": (23.6345, -102.5528),
            "BR": (-14.2350, -51.9253),
            "IN": (20.5937, 78.9629),
            "AE": (23.4241, 53.8478),
            "SA": (23.8859, 45.0792),
            "SG": (1.3521, 103.8198),
        }
        
        lat, lng = country_centroids.get(country_code, (0, 0))
        
        return await self.get_safety_score(
            latitude=lat,
            longitude=lng,
            country_code=country_code
        )
    
    async def get_advisories(self, country_code: str) -> List[Dict[str, Any]]:
        """
        Get travel advisories from multiple government sources.
        
        Aggregates and normalizes advisories from:
        - US State Department
        - UK FCDO
        - Australian Smartraveller
        """
        advisories = []
        
        country_data = COUNTRY_SAFETY_DATA.get(country_code.upper())
        if not country_data:
            return []
        
        advisory_level = country_data.get("advisory_level", 2)
        
        # US State Department advisory (simulated - in production would call API)
        us_levels = {
            1: "Exercise Normal Precautions",
            2: "Exercise Increased Caution",
            3: "Reconsider Travel",
            4: "Do Not Travel"
        }
        
        advisories.append({
            "source": "US State Department",
            "country": country_code.upper(),
            "level": advisory_level,
            "level_description": us_levels.get(advisory_level, "Unknown"),
            "summary": self._generate_advisory_summary(country_data, advisory_level),
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "url": f"https://travel.state.gov/content/travel/en/traveladvisories/traveladvisories/{country_code.lower()}-travel-advisory.html"
        })
        
        # UK FCDO advisory
        uk_levels = {
            1: "See our travel advice before travelling",
            2: "Advise against all but essential travel to parts",
            3: "Advise against all but essential travel",
            4: "Advise against all travel"
        }
        
        advisories.append({
            "source": "UK Foreign Office (FCDO)",
            "country": country_code.upper(),
            "level": advisory_level,
            "level_description": uk_levels.get(advisory_level, "Unknown"),
            "summary": f"Check our advice for {country_data['name']} for the latest safety and security information.",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "url": f"https://www.gov.uk/foreign-travel-advice/{country_data['name'].lower().replace(' ', '-')}"
        })
        
        # Australian Smartraveller
        au_levels = {
            1: "Exercise normal safety precautions",
            2: "Exercise a high degree of caution",
            3: "Reconsider your need to travel",
            4: "Do not travel"
        }
        
        advisories.append({
            "source": "Australian Smartraveller",
            "country": country_code.upper(),
            "level": advisory_level,
            "level_description": au_levels.get(advisory_level, "Unknown"),
            "summary": f"Latest advice for {country_data['name']} including safety, security, and local laws.",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "url": f"https://www.smartraveller.gov.au/destinations/{country_data['name'].lower().replace(' ', '-')}"
        })
        
        return advisories
    
    async def get_nearby_incidents(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 10,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent safety incidents near a location."""
        # In production, this would query a real incident database
        # For now, return sample data based on location risk
        
        incidents = []
        
        # Sample incident types based on location
        incident_types = [
            {"type": "theft", "severity": "low", "description": "Pickpocketing reported"},
            {"type": "scam", "severity": "low", "description": "Tourist scam reported"},
            {"type": "crime", "severity": "medium", "description": "Street crime incident"},
        ]
        
        # Generate sample incidents based on location
        import random
        random.seed(int(latitude * 1000 + longitude * 1000))
        
        num_incidents = random.randint(0, 5)
        for i in range(num_incidents):
            inc_type = random.choice(incident_types)
            incidents.append({
                "id": f"inc_{i}_{int(latitude*100)}_{int(longitude*100)}",
                "type": inc_type["type"],
                "severity": inc_type["severity"],
                "description": inc_type["description"],
                "location": {
                    "lat": latitude + random.uniform(-0.01, 0.01),
                    "lng": longitude + random.uniform(-0.01, 0.01)
                },
                "reported_at": datetime.now(timezone.utc).isoformat(),
                "verified": random.choice([True, False])
            })
        
        return incidents[:limit]
    
    async def get_safety_zones(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 5
    ) -> List[Dict[str, Any]]:
        """
        Get safety zone GeoJSON features for map display.
        
        Returns zones with safety scoring for visualization.
        """
        zones = []
        
        # Generate grid of zones around location
        grid_size = 0.02  # ~2km cells
        
        for lat_offset in [-grid_size, 0, grid_size]:
            for lng_offset in [-grid_size, 0, grid_size]:
                zone_lat = latitude + lat_offset
                zone_lng = longitude + lng_offset
                
                # Calculate zone safety score
                import random
                random.seed(int(zone_lat * 10000 + zone_lng * 10000))
                base_score = random.randint(50, 95)
                
                # Determine color based on score
                if base_score >= 80:
                    color = "#22c55e"  # green
                elif base_score >= 60:
                    color = "#eab308"  # yellow
                elif base_score >= 40:
                    color = "#f97316"  # orange
                else:
                    color = "#ef4444"  # red
                
                zones.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[
                            [zone_lng - grid_size/2, zone_lat - grid_size/2],
                            [zone_lng + grid_size/2, zone_lat - grid_size/2],
                            [zone_lng + grid_size/2, zone_lat + grid_size/2],
                            [zone_lng - grid_size/2, zone_lat + grid_size/2],
                            [zone_lng - grid_size/2, zone_lat - grid_size/2],
                        ]]
                    },
                    "properties": {
                        "safety_score": base_score,
                        "risk_level": self._get_risk_level(base_score),
                        "color": color,
                        "opacity": 0.3
                    }
                })
        
        return zones
    
    def _get_risk_level(self, score: int) -> str:
        """Convert score to risk level."""
        if score >= 80:
            return "low"
        elif score >= 60:
            return "moderate"
        elif score >= 40:
            return "high"
        else:
            return "critical"
    
    def _get_temporal_adjustment(
        self, 
        latitude: float, 
        longitude: float
    ) -> Dict[str, Any]:
        """Calculate time-of-day safety adjustments."""
        # Get approximate local time
        utc_now = datetime.now(timezone.utc)
        
        # Rough timezone offset based on longitude
        offset_hours = int(longitude / 15)
        local_hour = (utc_now.hour + offset_hours) % 24
        
        # Night time penalty (10 PM - 6 AM)
        if local_hour >= 22 or local_hour < 6:
            modifier = -15
            period = "night"
            message = "Reduced safety scores during nighttime hours"
        elif local_hour >= 18 or local_hour < 7:
            modifier = -5
            period = "evening"
            message = "Slightly reduced safety during evening/early morning"
        else:
            modifier = 0
            period = "day"
            message = "Normal daytime safety conditions"
        
        return {
            "local_hour": local_hour,
            "period": period,
            "modifier": modifier,
            "message": message
        }
    
    def _build_factors(
        self,
        country_data: Dict,
        city: Optional[str],
        temporal: Dict
    ) -> List[Dict[str, Any]]:
        """Build list of contributing safety factors."""
        factors = []
        
        # Crime factors
        crime = country_data["crime"]
        if crime["violent"] > 50:
            factors.append({
                "category": "crime",
                "type": "negative",
                "severity": "high",
                "description": "Elevated violent crime rates"
            })
        if crime["petty"] > 50:
            factors.append({
                "category": "crime",
                "type": "negative", 
                "severity": "medium",
                "description": "High incidence of petty theft and pickpocketing"
            })
        if crime["scam"] > 50:
            factors.append({
                "category": "crime",
                "type": "negative",
                "severity": "medium",
                "description": "Common tourist scams in this area"
            })
        
        # Health factors
        health = country_data["health"]
        if health["disease"] > 40:
            factors.append({
                "category": "health",
                "type": "negative",
                "severity": "medium",
                "description": "Elevated disease risk - check vaccinations"
            })
        if health["healthcare"] < 60:
            factors.append({
                "category": "health",
                "type": "negative",
                "severity": "high",
                "description": "Limited healthcare infrastructure"
            })
        
        # Political factors
        if country_data["political"] > 50:
            factors.append({
                "category": "political",
                "type": "negative",
                "severity": "high",
                "description": "Political instability concerns"
            })
        
        # Temporal factors
        if temporal.get("modifier", 0) < 0:
            factors.append({
                "category": "temporal",
                "type": "warning",
                "severity": "medium",
                "description": temporal.get("message", "Time-based safety adjustment")
            })
        
        # Positive factors
        if country_data["infrastructure"] > 80:
            factors.append({
                "category": "infrastructure",
                "type": "positive",
                "severity": "low",
                "description": "Reliable infrastructure and transportation"
            })
        if health["healthcare"] > 85:
            factors.append({
                "category": "health",
                "type": "positive",
                "severity": "low",
                "description": "Excellent healthcare facilities available"
            })
        
        return factors
    
    def _generate_advisory_summary(
        self,
        country_data: Dict,
        level: int
    ) -> str:
        """Generate advisory summary text."""
        summaries = {
            1: f"Exercise normal precautions when traveling to {country_data['name']}.",
            2: f"Exercise increased caution in {country_data['name']} due to elevated risks.",
            3: f"Reconsider travel to {country_data['name']} due to significant safety concerns.",
            4: f"Do not travel to {country_data['name']} due to serious security risks."
        }
        return summaries.get(level, summaries[2])
    
    async def _reverse_geocode(
        self,
        latitude: float,
        longitude: float
    ) -> str:
        """Reverse geocode coordinates to country code."""
        # Simple approximation based on coordinates
        # In production, would use a geocoding service
        
        if 24 < latitude < 50 and -125 < longitude < -66:
            return "US"
        elif 49 < latitude < 61 and -11 < longitude < 2:
            return "GB"
        elif 30 < latitude < 46 and 129 < longitude < 146:
            return "JP"
        elif 41 < latitude < 51 and -5 < longitude < 10:
            return "FR"
        elif 47 < latitude < 55 and 5 < longitude < 15:
            return "DE"
        elif 5 < latitude < 21 and 97 < longitude < 106:
            return "TH"
        
        return "US"  # Default
    
    async def close(self):
        """Close HTTP client."""
        await self.http_client.aclose()
