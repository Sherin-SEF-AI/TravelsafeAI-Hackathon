import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
    Globe,
    ChevronRight,
    Shirt,
    Heart,
    Wine,
    AlertTriangle,
    Search,
    FileText,
    Building2,
    Laptop,
    Languages,
    MessageSquare
} from 'lucide-react'
import './Cultural.css'

const COUNTRIES = [
    { code: 'SA', name: 'Saudi Arabia', flag: '🇸🇦' },
    { code: 'JP', name: 'Japan', flag: '🇯🇵' },
    { code: 'IN', name: 'India', flag: '🇮🇳' },
    { code: 'AE', name: 'UAE', flag: '🇦🇪' },
    { code: 'TH', name: 'Thailand', flag: '🇹🇭' },
    { code: 'SG', name: 'Singapore', flag: '🇸🇬' },
]

const CULTURAL_DATA: Record<string, any> = {
    SA: {
        name: 'Saudi Arabia',
        flag: '🇸🇦',
        dress_code: {
            general: 'Conservative dress required for all genders',
            women: 'Abaya not mandatory for tourists but modest loose-fitting clothes required. Cover arms, legs, and avoid tight clothing.',
            religious_sites: 'Strict modest dress. Women may need head covering at some mosques.'
        },
        behavior: [
            'No public displays of affection',
            'No eating/drinking in public during Ramadan daylight hours',
            'Use right hand for greetings and eating',
            'Never photograph people without permission'
        ],
        lgbtq: { status: 'Illegal', risk: 'Extreme', note: 'Punishable by death' },
        alcohol: 'Completely prohibited',
        gestures_avoid: ['Thumbs up', 'Pointing with index finger', 'Showing soles of feet']
    },
    JP: {
        name: 'Japan',
        flag: '🇯🇵',
        dress_code: {
            general: 'Smart casual widely accepted',
            temples: 'Modest dress, shoulders and knees covered',
            tattoos: 'May be denied entry to onsen, gyms, and pools'
        },
        behavior: [
            'Do NOT tip - considered rude',
            'Bow when greeting (15-30 degrees)',
            'Speak quietly in public',
            'Never stick chopsticks upright in rice'
        ],
        lgbtq: { status: 'Legal', risk: 'Low', note: 'Generally safe but discretion advised' },
        alcohol: 'Legal, drinking age 20',
        gestures_avoid: ['Pointing with finger', 'Blowing nose in public', 'Eating while walking']
    },
    TH: {
        name: 'Thailand',
        flag: '🇹🇭',
        dress_code: {
            general: 'Casual but modest appreciated',
            temples: 'Cover shoulders and knees',
            palace: 'Strict dress code - no shorts, tanks, sandals'
        },
        behavior: [
            'NEVER disrespect the King (serious crime)',
            'Never touch someones head',
            'Never point feet at Buddha or people',
            'Women should not touch monks'
        ],
        lgbtq: { status: 'Legal', risk: 'Low', note: 'One of Asias most LGBTQ-friendly destinations' },
        alcohol: 'Legal but no sales 2-5 PM and midnight-11 AM',
        gestures_avoid: ['Touching heads', 'Pointing feet', 'Public anger displays']
    }
}

const TRAVEL_TOOLS = [
    { path: '/dashboard', icon: Globe, label: 'Travel Dashboard', color: '#0891b2', desc: 'Weather, Currency, Flights' },
    { path: '/visa', icon: Globe, label: 'Visa Checker', color: '#0d9488', desc: 'Check requirements' },
    { path: '/visa/documents', icon: FileText, label: 'Documents', color: '#3b82f6', desc: 'Prepare checklist' },
    { path: '/visa/digital-nomad', icon: Laptop, label: 'Digital Nomad', color: '#7c3aed', desc: 'Work visas' },
    { path: '/visa/embassies', icon: Building2, label: 'Embassies', color: '#2563eb', desc: 'Find locations' },
    { path: '/visa/translate', icon: Languages, label: 'Translate', color: '#f59e0b', desc: 'Travel phrases' },
    { path: '/ai/chat', icon: MessageSquare, label: 'AI Assistant', color: '#10b981', desc: 'Ask anything' },
]

export default function Cultural() {
    const navigate = useNavigate()
    const { countryCode } = useParams()
    const [selectedCountry, setSelectedCountry] = useState(countryCode?.toUpperCase() || '')
    const [searchQuery, setSearchQuery] = useState('')

    const countryData = selectedCountry ? CULTURAL_DATA[selectedCountry] : null

    const filteredCountries = COUNTRIES.filter(c =>
        c.name.toLowerCase().includes(searchQuery.toLowerCase())
    )

    return (
        <div className="cultural-page">
            <div className="cultural-header">
                <h1>
                    <Globe size={28} />
                    Travel Guide & Tools
                </h1>
                <p>Essential travel resources for your journey</p>
            </div>

            {/* Travel Tools Grid */}
            <div className="travel-tools-section">
                <h2>🌍 Travel Tools</h2>
                <div className="travel-tools-grid">
                    {TRAVEL_TOOLS.map(tool => (
                        <button
                            key={tool.path}
                            className="travel-tool-card"
                            onClick={() => navigate(tool.path)}
                            style={{ '--tool-color': tool.color } as React.CSSProperties}
                        >
                            <div className="tool-icon">
                                <tool.icon size={24} />
                            </div>
                            <div className="tool-info">
                                <span className="tool-label">{tool.label}</span>
                                <span className="tool-desc">{tool.desc}</span>
                            </div>
                            <ChevronRight size={18} className="tool-arrow" />
                        </button>
                    ))}
                </div>
            </div>

            <div className="cultural-content">
                <div className="country-selector">
                    <h2>🏛️ Cultural Safety Guide</h2>
                    <div className="search-box">
                        <Search size={18} />
                        <input
                            type="text"
                            placeholder="Search country..."
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                        />
                    </div>

                    <div className="country-list">
                        {filteredCountries.map(country => (
                            <button
                                key={country.code}
                                className={`country-btn ${selectedCountry === country.code ? 'active' : ''}`}
                                onClick={() => setSelectedCountry(country.code)}
                            >
                                <span className="country-flag">{country.flag}</span>
                                <span className="country-name">{country.name}</span>
                                <ChevronRight size={16} />
                            </button>
                        ))}
                    </div>
                </div>

                <div className="cultural-details">
                    {!countryData ? (
                        <div className="select-prompt">
                            <Globe size={64} />
                            <h3>Select a Country</h3>
                            <p>Choose a destination to view cultural safety guidance</p>
                        </div>
                    ) : (
                        <div className="cultural-guide">
                            <div className="guide-header">
                                <span className="guide-flag">{countryData.flag}</span>
                                <h2>{countryData.name}</h2>
                            </div>

                            <section className="guide-section">
                                <h3><Shirt size={20} /> Dress Code</h3>
                                <div className="section-content">
                                    {Object.entries(countryData.dress_code).map(([key, value]) => (
                                        <div key={key} className="info-item">
                                            <span className="info-label">{key.charAt(0).toUpperCase() + key.slice(1).replace('_', ' ')}</span>
                                            <span className="info-value">{value as string}</span>
                                        </div>
                                    ))}
                                </div>
                            </section>

                            <section className="guide-section">
                                <h3><AlertTriangle size={20} /> Important Behaviors</h3>
                                <ul className="behavior-list">
                                    {countryData.behavior.map((item: string, i: number) => (
                                        <li key={i}>{item}</li>
                                    ))}
                                </ul>
                            </section>

                            <section className="guide-section">
                                <h3><Heart size={20} /> LGBTQ+ Safety</h3>
                                <div className={`lgbtq-card risk-${countryData.lgbtq.risk.toLowerCase()}`}>
                                    <div className="lgbtq-status">
                                        <span className="status-label">Legal Status:</span>
                                        <span className="status-value">{countryData.lgbtq.status}</span>
                                    </div>
                                    <div className="lgbtq-risk">
                                        <span className="risk-badge">{countryData.lgbtq.risk} Risk</span>
                                    </div>
                                    <p className="lgbtq-note">{countryData.lgbtq.note}</p>
                                </div>
                            </section>

                            <section className="guide-section">
                                <h3><Wine size={20} /> Alcohol & Substances</h3>
                                <p className="alcohol-info">{countryData.alcohol}</p>
                            </section>

                            <section className="guide-section">
                                <h3><AlertTriangle size={20} /> Gestures to Avoid</h3>
                                <div className="gestures-list">
                                    {countryData.gestures_avoid.map((gesture: string, i: number) => (
                                        <span key={i} className="gesture-tag">❌ {gesture}</span>
                                    ))}
                                </div>
                            </section>
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}

