"""
TravelSafe AI - Cultural Content Seeding

Initial content for priority destinations with comprehensive guidance.
"""

from typing import List, Dict, Any
from datetime import datetime, timezone

from ..models.schema import (
    CulturalContent, SeverityLevel, SourceType, ReviewStatus
)


def get_seed_content() -> List[CulturalContent]:
    """Get initial cultural content for priority countries."""
    
    content = []
    
    # ========================================================================
    # SAUDI ARABIA - High cultural sensitivity
    # ========================================================================
    
    # Dress Code
    content.append(CulturalContent(
        id="sa_dress_general",
        country_code="SA",
        topic_id="topic_dress_code",
        topic_key="dress_code",
        context="everywhere",
        title="General Dress Code in Saudi Arabia",
        summary="Conservative dress required. Women should wear loose, full-length clothing. Men should avoid shorts in public.",
        content="""
## General Requirements

Saudi Arabia enforces conservative dress standards based on Islamic law.

### For Women
- **Abaya**: While no longer legally required for tourists, wearing a loose abaya is strongly recommended
- Cover shoulders and knees at minimum
- Avoid tight or revealing clothing
- Headscarves recommended but not required for non-Muslims in most areas

### For Men
- Long trousers preferred (shorts acceptable in some tourist areas)
- Shirts with sleeves
- Avoid very tight clothing

### Religious Sites
- Stricter requirements apply at mosques and holy sites
- Women must cover hair
- Loose, full-length clothing required

### Beach/Pool Areas
- Western swimwear acceptable at hotel pools and private beaches
- Cover up when leaving pool/beach area
        """,
        severity=SeverityLevel.WARNING,
        source_type=SourceType.OFFICIAL,
        source_references=["Saudi Tourism Authority", "UK FCDO"],
        review_status=ReviewStatus.APPROVED
    ))
    
    # LGBTQ+ Safety
    content.append(CulturalContent(
        id="sa_lgbtq",
        country_code="SA",
        topic_id="topic_lgbtq_safety",
        topic_key="lgbtq_safety",
        context="everywhere",
        title="LGBTQ+ Safety in Saudi Arabia",
        summary="Same-sex relations are illegal and can carry severe penalties including death. Extreme caution required.",
        content="""
## Legal Status

⚠️ **DANGER**: Same-sex sexual conduct is illegal in Saudi Arabia and can be punished severely.

### Key Points
- Same-sex relations are criminalized under Sharia law
- Penalties can include imprisonment, corporal punishment, and potentially death
- No legal recognition of same-sex relationships
- Public displays of affection between same-sex couples are illegal

### Recommendations
- LGBTQ+ travelers should carefully consider whether to visit
- No public displays of affection of any kind
- Be extremely cautious on dating apps (they may be monitored)
- Do not disclose sexual orientation

### Resources
- If you must travel, maintain contact with your embassy
- International LGBTQ+ travel advisories recommend against travel
        """,
        severity=SeverityLevel.DANGER,
        source_type=SourceType.OFFICIAL,
        source_references=["US State Department", "UK FCDO", "ILGA World"],
        review_status=ReviewStatus.APPROVED
    ))
    
    # ========================================================================
    # JAPAN - Cultural etiquette focus
    # ========================================================================
    
    content.append(CulturalContent(
        id="jp_dress_general",
        country_code="JP",
        topic_id="topic_dress_code",
        topic_key="dress_code",
        context="everywhere",
        title="Dress Code in Japan",
        summary="Generally relaxed but conservative at temples and in business settings. Remove shoes when entering homes and some establishments.",
        content="""
## General Guidelines

Japan has a relaxed dress code for tourists but values neatness and appropriateness.

### Everyday Wear
- Casual clothing is acceptable in most places
- Neat appearance valued - avoid overly scruffy looks
- Comfortable walking shoes recommended

### Religious Sites (Temples & Shrines)
- Cover shoulders and knees
- Avoid very casual beachwear
- Some sites prohibit photographs

### Business Settings
- Conservative business attire expected
- Dark suits for men, conservative dress/suit for women
- Quality matters - well-made clothing preferred

### Onsen (Hot Springs) & Traditional Ryokan
- Tattoos may be restricted (some onsen ban visible tattoos)
- Yukata (light robe) provided for wearing around ryokan

### Important: Shoes
- Remove shoes when entering homes
- Remove shoes at many temples, traditional restaurants, ryokan
- Indoor slippers often provided
        """,
        severity=SeverityLevel.ADVISORY,
        source_type=SourceType.CURATED,
        source_references=["Japan National Tourism Organization"],
        review_status=ReviewStatus.APPROVED
    ))
    
    content.append(CulturalContent(
        id="jp_lgbtq",
        country_code="JP",
        topic_id="topic_lgbtq_safety",
        topic_key="lgbtq_safety",
        context="everywhere",
        title="LGBTQ+ Safety in Japan",
        summary="Same-sex relations are legal. Generally safe but limited legal protections. Subtle discrimination exists.",
        content="""
## Legal Status

Same-sex sexual activity is legal in Japan, but same-sex marriages are not recognized at the national level.

### Current Situation
- No national anti-discrimination laws based on sexual orientation
- Some cities (Tokyo's Shibuya, Setagaya) recognize same-sex partnerships
- Growing social acceptance, especially in urban areas
- LGBTQ+ community generally keeps low profile

### Safety
- Japan is generally safe for LGBTQ+ travelers
- Violence against LGBTQ+ individuals is rare
- Public displays of affection uncommon regardless of orientation

### LGBTQ+ Friendly Areas
- **Tokyo**: Shinjuku Ni-chome is the main LGBTQ+ district
- **Osaka**: Doyama district has LGBTQ+ venues
- Pride events held in major cities

### Tips
- Dating apps work normally
- Higher-end hotels are typically welcoming
- Rural areas may be less familiar with LGBTQ+ visibility
        """,
        severity=SeverityLevel.INFORMATIONAL,
        source_type=SourceType.CURATED,
        source_references=["ILGA World", "Lonely Planet"],
        review_status=ReviewStatus.APPROVED
    ))
    
    # ========================================================================
    # INDIA - Religious and photography sensitivity
    # ========================================================================
    
    content.append(CulturalContent(
        id="in_dress_religious",
        country_code="IN",
        topic_id="topic_dress_code",
        topic_key="dress_code",
        context="religious_sites",
        title="Dress Code for Religious Sites in India",
        summary="Cover shoulders and knees. Remove shoes. Cover head at Sikh temples (gurdwaras). Modest dress essential.",
        content="""
## Religious Site Dress Requirements

India has diverse religious traditions with specific dress codes.

### Hindu Temples
- Cover shoulders and knees
- Remove shoes before entering
- Leather items may need to be removed
- Some temples don't allow non-Hindus in inner sanctums

### Mosques
- Women: Cover head, arms, and legs
- Men: Long trousers recommended
- Remove shoes
- Non-Muslims may not enter during prayer times

### Sikh Gurdwaras
- Cover your head (scarves provided)
- Remove shoes
- Modest clothing required
- Free food (langar) available to all

### Jain Temples
- Remove all leather items including belts, wallets
- Modest clothing
- Photography often restricted

### Churches
- Modest clothing
- Remove hats (men)
        """,
        severity=SeverityLevel.WARNING,
        source_type=SourceType.CURATED,
        source_references=["India Tourism", "Lonely Planet India"],
        review_status=ReviewStatus.APPROVED
    ))
    
    content.append(CulturalContent(
        id="in_photography",
        country_code="IN",
        topic_id="topic_photography",
        topic_key="photography",
        context="everywhere",
        title="Photography Rules in India",
        summary="Ask permission before photographing people. Many sites charge camera fees. Military/government buildings prohibited.",
        content="""
## Photography Guidelines

### Photographing People
- **Always ask permission** before photographing individuals
- Many people, especially women, prefer not to be photographed
- Religious ascetics (sadhus) may ask for payment
- Never photograph people bathing at ghats without permission

### Site Restrictions
- Many monuments charge camera fees
- Tripods often require special permits
- Flash photography prohibited in museums and some temples
- Some temple interiors prohibit all photography

### Prohibited Photography
- Military installations - **illegal to photograph**
- Government buildings - restricted
- Airport security areas
- Border areas

### Consequences
- Violating photography rules at military sites can lead to arrest
- Unauthorized photography at some monuments leads to fines
- Drone photography requires permits
        """,
        severity=SeverityLevel.WARNING,
        source_type=SourceType.CURATED,
        source_references=["India Tourism", "Archaeological Survey of India"],
        review_status=ReviewStatus.APPROVED
    ))
    
    # ========================================================================
    # UAE (Dubai) - Moderate but specific rules
    # ========================================================================
    
    content.append(CulturalContent(
        id="ae_lgbtq",
        country_code="AE",
        topic_id="topic_lgbtq_safety",
        topic_key="lgbtq_safety",
        context="everywhere",
        title="LGBTQ+ Safety in UAE",
        summary="Same-sex relations are illegal. Be extremely discreet. Penalties include imprisonment.",
        content="""
## Legal Status

⚠️ **DANGER**: Same-sex sexual conduct is illegal in the UAE.

### Legal Situation
- Same-sex relations criminalized under federal law
- Penalties include imprisonment and deportation
- Sharia law applies in some cases
- No recognition of same-sex relationships

### In Practice
- Enforcement varies but arrests do occur
- Dating apps may be monitored
- Discretion is essential

### Recommendations
- Avoid public displays of affection
- Be cautious on social media and dating apps
- Book hotels as "two beds" if traveling with same-sex partner
- Consider whether travel is essential

### Dubai Context
- While Dubai appears cosmopolitan, laws still apply
- Western-style nightlife doesn't mean Western laws
- Arrests of LGBTQ+ tourists have occurred
        """,
        severity=SeverityLevel.DANGER,
        source_type=SourceType.OFFICIAL,
        source_references=["US State Department", "UK FCDO"],
        review_status=ReviewStatus.APPROVED
    ))
    
    content.append(CulturalContent(
        id="ae_substances",
        country_code="AE",
        topic_id="topic_substance_regulations",
        topic_key="substance_regulations",
        context="everywhere",
        title="Alcohol and Drug Laws in UAE",
        summary="Alcohol only at licensed venues. Zero tolerance for drugs. Some medications require permits.",
        content="""
## Substance Regulations

### Alcohol
- Legal in licensed venues (hotels, restaurants, clubs)
- Drinking age is 21
- Public intoxication is illegal
- Driving with any alcohol is illegal (zero tolerance)
- Ramadan: Alcohol consumption restricted during fasting hours

### Drugs
⚠️ **EXTREME DANGER**: UAE has zero tolerance for drugs
- Even trace amounts can lead to 4+ years imprisonment
- This includes trace residue on clothing/bags
- Some customs screening is very thorough
- Drug trafficking carries death penalty

### Prescription Medications
- Many medications legal elsewhere are controlled in UAE
- **Always carry prescription and doctor's letter**
- Check with UAE embassy before traveling with medication
- Restricted substances include: codeine, tramadol, some sleeping pills, some anxiety medications

### CBD Products
- CBD is illegal - don't bring any CBD products
        """,
        severity=SeverityLevel.DANGER,
        source_type=SourceType.OFFICIAL,
        source_references=["UAE Ministry of Interior", "UK FCDO"],
        review_status=ReviewStatus.APPROVED
    ))
    
    # ========================================================================
    # THAILAND - Common tourist concerns
    # ========================================================================
    
    content.append(CulturalContent(
        id="th_religious",
        country_code="TH",
        topic_id="topic_religious_observance",
        topic_key="religious_observance",
        context="everywhere",
        title="Religious and Royal Customs in Thailand",
        summary="Show extreme respect for the monarchy. Never disrespect Buddha images. Remove shoes at temples.",
        content="""
## Religious and Royal Protocols

### The Monarchy
⚠️ **CRITICAL**: Thailand has strict lèse-majesté laws
- Never make negative comments about the Royal Family
- Stand when the royal anthem plays (before movies, etc.)
- Currency has the King's image - don't step on money
- Violations can result in imprisonment

### Buddha Images
- Treat all Buddha images with respect
- Never climb on Buddha statues for photos
- Buddha tattoos can be problematic (don't show them)
- Don't point feet at Buddha images

### Temple Etiquette
- Remove shoes before entering buildings
- Cover shoulders and knees
- Women should never touch monks
- Sit with feet pointed away from altars
- Don't point at sacred objects

### Buddhist Holidays
- Alcohol sales banned on major Buddhist holidays
- Visakha Bucha, Makha Bucha, Asanha Bucha
        """,
        severity=SeverityLevel.DANGER,
        source_type=SourceType.OFFICIAL,
        source_references=["Tourism Authority of Thailand", "UK FCDO"],
        review_status=ReviewStatus.APPROVED
    ))
    
    return content


def get_emergency_phrases() -> Dict[str, Dict[str, Any]]:
    """Get emergency phrases with translations."""
    
    return {
        "JP": {
            "language": "Japanese",
            "phrases": {
                "help": {"local": "助けて!", "phonetic": "Tasukete!"},
                "police": {"local": "警察!", "phonetic": "Keisatsu!"},
                "hospital": {"local": "病院", "phonetic": "Byouin"},
                "doctor": {"local": "医者が必要です", "phonetic": "Isha ga hitsuyou desu"},
                "fire": {"local": "火事!", "phonetic": "Kaji!"},
                "no_understand": {"local": "わかりません", "phonetic": "Wakarimasen"},
                "embassy": {"local": "大使館に電話してください", "phonetic": "Taishikan ni denwa shite kudasai"},
            },
            "emergency_number": "110 (Police), 119 (Fire/Ambulance)"
        },
        "TH": {
            "language": "Thai",
            "phrases": {
                "help": {"local": "ช่วยด้วย!", "phonetic": "Chuay duay!"},
                "police": {"local": "ตำรวจ!", "phonetic": "Tamruat!"},
                "hospital": {"local": "โรงพยาบาล", "phonetic": "Rong phayaban"},
                "doctor": {"local": "ต้องการหมอ", "phonetic": "Tong kaan mor"},
            },
            "emergency_number": "191 (Police), 1669 (Ambulance)"
        },
        "AE": {
            "language": "Arabic",
            "phrases": {
                "help": {"local": "!ساعدني", "phonetic": "Saa'idni!"},
                "police": {"local": "!شرطة", "phonetic": "Shurta!"},
                "hospital": {"local": "مستشفى", "phonetic": "Mustashfa"},
            },
            "emergency_number": "999 (All emergencies)"
        },
        "IN": {
            "language": "Hindi",
            "phrases": {
                "help": {"local": "बचाओ!", "phonetic": "Bachao!"},
                "police": {"local": "पुलिस!", "phonetic": "Police!"},
                "hospital": {"local": "अस्पताल", "phonetic": "Aspatal"},
            },
            "emergency_number": "112 (All emergencies)"
        },
    }
