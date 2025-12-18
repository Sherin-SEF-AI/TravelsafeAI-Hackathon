"""
Voice Emergency Hotline API
One-tap emergency calling with localized phrases
"""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from typing import List, Dict

router = APIRouter(prefix="/hotline", tags=["Emergency Hotline"])

# Emergency data per country
EMERGENCY_DATA: Dict[str, dict] = {
    "US": {
        "country": "United States",
        "flag": "🇺🇸",
        "police": "911",
        "ambulance": "911",
        "fire": "911",
        "phrases": {
            "help": {"text": "Help! Call the police!", "lang": "en-US"},
            "ambulance": {"text": "I need an ambulance!", "lang": "en-US"},
            "fire": {"text": "Fire! Call the fire department!", "lang": "en-US"},
        }
    },
    "FR": {
        "country": "France",
        "flag": "🇫🇷",
        "police": "17",
        "ambulance": "15",
        "fire": "18",
        "phrases": {
            "help": {"text": "Au secours! Appelez la police!", "lang": "fr-FR"},
            "ambulance": {"text": "J'ai besoin d'une ambulance!", "lang": "fr-FR"},
            "fire": {"text": "Au feu! Appelez les pompiers!", "lang": "fr-FR"},
        }
    },
    "DE": {
        "country": "Germany",
        "flag": "🇩🇪",
        "police": "110",
        "ambulance": "112",
        "fire": "112",
        "phrases": {
            "help": {"text": "Hilfe! Rufen Sie die Polizei!", "lang": "de-DE"},
            "ambulance": {"text": "Ich brauche einen Krankenwagen!", "lang": "de-DE"},
            "fire": {"text": "Feuer! Rufen Sie die Feuerwehr!", "lang": "de-DE"},
        }
    },
    "ES": {
        "country": "Spain",
        "flag": "🇪🇸",
        "police": "091",
        "ambulance": "061",
        "fire": "080",
        "phrases": {
            "help": {"text": "¡Socorro! ¡Llame a la policía!", "lang": "es-ES"},
            "ambulance": {"text": "¡Necesito una ambulancia!", "lang": "es-ES"},
            "fire": {"text": "¡Fuego! ¡Llame a los bomberos!", "lang": "es-ES"},
        }
    },
    "JP": {
        "country": "Japan",
        "flag": "🇯🇵",
        "police": "110",
        "ambulance": "119",
        "fire": "119",
        "phrases": {
            "help": {"text": "助けて!警察を呼んで!", "lang": "ja-JP"},
            "ambulance": {"text": "救急車を呼んでください!", "lang": "ja-JP"},
            "fire": {"text": "火事だ!消防車を呼んで!", "lang": "ja-JP"},
        }
    },
    "CN": {
        "country": "China",
        "flag": "🇨🇳",
        "police": "110",
        "ambulance": "120",
        "fire": "119",
        "phrases": {
            "help": {"text": "救命!请叫警察!", "lang": "zh-CN"},
            "ambulance": {"text": "我需要救护车!", "lang": "zh-CN"},
            "fire": {"text": "着火了!请叫消防队!", "lang": "zh-CN"},
        }
    },
    "IN": {
        "country": "India",
        "flag": "🇮🇳",
        "police": "100",
        "ambulance": "102",
        "fire": "101",
        "phrases": {
            "help": {"text": "Help! Call the police!", "lang": "en-IN"},
            "ambulance": {"text": "I need an ambulance!", "lang": "en-IN"},
            "fire": {"text": "Fire! Call the fire department!", "lang": "en-IN"},
        }
    },
    "AE": {
        "country": "UAE",
        "flag": "🇦🇪",
        "police": "999",
        "ambulance": "998",
        "fire": "997",
        "phrases": {
            "help": {"text": "النجدة! اتصل بالشرطة!", "lang": "ar-AE"},
            "ambulance": {"text": "أحتاج إسعاف!", "lang": "ar-AE"},
            "fire": {"text": "حريق! اتصل بالإطفاء!", "lang": "ar-AE"},
        }
    },
    "TH": {
        "country": "Thailand",
        "flag": "🇹🇭",
        "police": "191",
        "ambulance": "1669",
        "fire": "199",
        "phrases": {
            "help": {"text": "ช่วยด้วย! โทรหาตำรวจ!", "lang": "th-TH"},
            "ambulance": {"text": "ต้องการรถพยาบาล!", "lang": "th-TH"},
            "fire": {"text": "ไฟไหม้! โทรหาดับเพลิง!", "lang": "th-TH"},
        }
    },
    "IT": {
        "country": "Italy",
        "flag": "🇮🇹",
        "police": "113",
        "ambulance": "118",
        "fire": "115",
        "phrases": {
            "help": {"text": "Aiuto! Chiamate la polizia!", "lang": "it-IT"},
            "ambulance": {"text": "Ho bisogno di un'ambulanza!", "lang": "it-IT"},
            "fire": {"text": "Fuoco! Chiamate i pompieri!", "lang": "it-IT"},
        }
    },
}

class EmergencyPhrase(BaseModel):
    text: str
    lang: str

class HotlineResponse(BaseModel):
    country: str
    flag: str
    police: str
    ambulance: str
    fire: str
    phrases: Dict[str, EmergencyPhrase]

@router.get("/countries")
async def get_countries():
    """Get list of supported countries"""
    return [
        {"code": code, "name": data["country"], "flag": data["flag"]}
        for code, data in EMERGENCY_DATA.items()
    ]

@router.get("/{country_code}", response_model=HotlineResponse)
async def get_hotline(country_code: str):
    """Get emergency numbers and phrases for a country"""
    code = country_code.upper()
    if code not in EMERGENCY_DATA:
        code = "US"  # Default fallback
    
    data = EMERGENCY_DATA[code]
    return HotlineResponse(
        country=data["country"],
        flag=data["flag"],
        police=data["police"],
        ambulance=data["ambulance"],
        fire=data["fire"],
        phrases={k: EmergencyPhrase(**v) for k, v in data["phrases"].items()}
    )
