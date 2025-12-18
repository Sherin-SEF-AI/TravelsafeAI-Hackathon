"""
TravelSafe AI - Emergency Phrase System

Essential safety phrases with translations and phonetics.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import logging

from ..content.seed_data import get_emergency_phrases

logger = logging.getLogger(__name__)


class EmergencyPhraseService:
    """
    Manages emergency phrases for travelers.
    
    Features:
    - Multi-language support
    - Phonetic pronunciations
    - Downloadable phrase cards
    - Offline access support
    """
    
    def __init__(self):
        # Load phrase data
        self._phrases = get_emergency_phrases()
        
        # Extended phrase database
        self._full_phrases = self._build_full_phrase_db()
    
    def _build_full_phrase_db(self) -> Dict[str, Dict]:
        """Build comprehensive phrase database."""
        
        # Core emergency phrases
        core_phrases = {
            "help": {"en": "Help!", "category": "emergency", "priority": 1},
            "police": {"en": "Police!", "category": "emergency", "priority": 1},
            "ambulance": {"en": "Ambulance!", "category": "medical", "priority": 1},
            "hospital": {"en": "Hospital", "category": "medical", "priority": 1},
            "doctor": {"en": "I need a doctor", "category": "medical", "priority": 1},
            "fire": {"en": "Fire!", "category": "emergency", "priority": 1},
            "emergency_call": {"en": "Please call emergency services", "category": "emergency", "priority": 1},
            "embassy": {"en": "I need to call my embassy", "category": "emergency", "priority": 2},
            "no_understand": {"en": "I don't understand", "category": "general", "priority": 2},
            "speak_english": {"en": "Do you speak English?", "category": "general", "priority": 2},
            "stop": {"en": "Stop!", "category": "emergency", "priority": 1},
            "leave_alone": {"en": "Leave me alone", "category": "safety", "priority": 1},
            "allergic": {"en": "I'm allergic", "category": "medical", "priority": 1},
            "medication": {"en": "I need my medication", "category": "medical", "priority": 1},
            "where_is": {"en": "Where is...?", "category": "general", "priority": 3},
            "thank_you": {"en": "Thank you", "category": "general", "priority": 3},
        }
        
        return core_phrases
    
    def get_phrases_for_country(
        self,
        country_code: str,
        category: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get emergency phrases for a specific country."""
        
        country_data = self._phrases.get(country_code, {})
        
        if not country_data:
            # Return English-only fallback
            return {
                "country_code": country_code,
                "language": "Local language not available",
                "phrases": {
                    key: {
                        "english": phrase["en"],
                        "local": phrase["en"],
                        "phonetic": phrase["en"],
                        "category": phrase["category"],
                        "priority": phrase["priority"]
                    }
                    for key, phrase in self._full_phrases.items()
                    if not category or phrase["category"] == category
                },
                "emergency_number": "Check local emergency number"
            }
        
        phrases = {}
        for key, phrase_data in country_data.get("phrases", {}).items():
            base_phrase = self._full_phrases.get(key, {"en": key, "category": "general", "priority": 2})
            
            if category and base_phrase.get("category") != category:
                continue
            
            phrases[key] = {
                "english": base_phrase["en"],
                "local": phrase_data.get("local", base_phrase["en"]),
                "phonetic": phrase_data.get("phonetic", ""),
                "audio_url": phrase_data.get("audio_url"),
                "category": base_phrase.get("category", "general"),
                "priority": base_phrase.get("priority", 2)
            }
        
        return {
            "country_code": country_code,
            "language": country_data.get("language", "Unknown"),
            "phrases": phrases,
            "emergency_number": country_data.get("emergency_number", "Check local emergency number")
        }
    
    def get_phrase_card(
        self,
        country_code: str,
        format: str = "text"
    ) -> str:
        """Generate downloadable phrase card."""
        
        data = self.get_phrases_for_country(country_code)
        
        if format == "text":
            return self._format_text_card(data)
        elif format == "html":
            return self._format_html_card(data)
        else:
            return self._format_text_card(data)
    
    def _format_text_card(self, data: Dict) -> str:
        """Format as plain text card."""
        
        lines = []
        lines.append("=" * 40)
        lines.append(f"EMERGENCY PHRASES - {data['country_code']}")
        lines.append(f"Language: {data['language']}")
        lines.append(f"Emergency: {data['emergency_number']}")
        lines.append("=" * 40)
        lines.append("")
        
        # Group by category
        categories = {}
        for key, phrase in data["phrases"].items():
            cat = phrase.get("category", "general")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append((key, phrase))
        
        # Output by priority
        for cat in ["emergency", "medical", "safety", "general"]:
            if cat not in categories:
                continue
            
            lines.append(f"--- {cat.upper()} ---")
            
            phrases = sorted(categories[cat], key=lambda x: x[1]["priority"])
            
            for key, phrase in phrases:
                lines.append(f"{phrase['english']}:")
                lines.append(f"  {phrase['local']}")
                if phrase.get("phonetic"):
                    lines.append(f"  [{phrase['phonetic']}]")
                lines.append("")
        
        return "\n".join(lines)
    
    def _format_html_card(self, data: Dict) -> str:
        """Format as HTML card for printing."""
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Emergency Phrases - {data['country_code']}</title>
    <style>
        body {{ font-family: Arial, sans-serif; padding: 20px; max-width: 400px; margin: 0 auto; }}
        .header {{ background: #dc3545; color: white; padding: 15px; text-align: center; border-radius: 8px; }}
        .emergency-number {{ font-size: 24px; font-weight: bold; }}
        .phrase {{ border: 1px solid #ddd; margin: 10px 0; padding: 10px; border-radius: 5px; }}
        .phrase.danger {{ border-left: 4px solid #dc3545; }}
        .phrase.medical {{ border-left: 4px solid #28a745; }}
        .english {{ color: #666; font-size: 12px; }}
        .local {{ font-size: 20px; font-weight: bold; }}
        .phonetic {{ color: #007bff; font-style: italic; }}
    </style>
</head>
<body>
    <div class="header">
        <h2>🆘 Emergency Phrases</h2>
        <div>{data['language']}</div>
        <div class="emergency-number">📞 {data['emergency_number']}</div>
    </div>
"""
        
        for key, phrase in sorted(data["phrases"].items(), key=lambda x: x[1]["priority"]):
            cat_class = phrase.get("category", "general")
            if cat_class in ["emergency", "safety"]:
                cat_class = "danger"
            
            html += f"""
    <div class="phrase {cat_class}">
        <div class="english">{phrase['english']}</div>
        <div class="local">{phrase['local']}</div>
        <div class="phonetic">{phrase.get('phonetic', '')}</div>
    </div>
"""
        
        html += "</body></html>"
        return html
    
    def get_quick_access_phrases(self, country_code: str) -> List[Dict]:
        """Get top priority phrases for one-tap access."""
        
        data = self.get_phrases_for_country(country_code, category="emergency")
        
        quick_phrases = []
        for key, phrase in data["phrases"].items():
            if phrase["priority"] == 1:
                quick_phrases.append({
                    "key": key,
                    "english": phrase["english"],
                    "local": phrase["local"],
                    "phonetic": phrase.get("phonetic", ""),
                    "audio_url": phrase.get("audio_url")
                })
        
        return quick_phrases[:6]  # Top 6 for quick access
    
    def search_phrase(
        self,
        query: str,
        country_code: Optional[str] = None
    ) -> List[Dict]:
        """Search for a phrase by meaning."""
        
        query_lower = query.lower()
        results = []
        
        for key, phrase in self._full_phrases.items():
            if query_lower in phrase["en"].lower() or query_lower in key.lower():
                result = {
                    "key": key,
                    "english": phrase["en"],
                    "category": phrase["category"]
                }
                
                if country_code:
                    country_data = self.get_phrases_for_country(country_code)
                    if key in country_data["phrases"]:
                        result["local"] = country_data["phrases"][key]["local"]
                        result["phonetic"] = country_data["phrases"][key].get("phonetic", "")
                
                results.append(result)
        
        return results
    
    def get_available_countries(self) -> List[str]:
        """Get list of countries with phrase translations."""
        return list(self._phrases.keys())
