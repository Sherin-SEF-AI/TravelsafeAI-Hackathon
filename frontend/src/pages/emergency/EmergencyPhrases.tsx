
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Volume2, Globe, Languages, Send } from 'lucide-react';
import './Emergency.css';

interface EmergencyPhrase {
    key: string;
    english: string;
    local: string;
    phonetic: string;
}

const SUPPORTED_COUNTRIES = [
    { code: 'FR', name: 'France', flag: '🇫🇷' },
    { code: 'DE', name: 'Germany', flag: '🇩🇪' },
    { code: 'ES', name: 'Spain', flag: '🇪🇸' },
    { code: 'JP', name: 'Japan', flag: '🇯🇵' },
    { code: 'CN', name: 'China', flag: '🇨🇳' },
    { code: 'TH', name: 'Thailand', flag: '🇹🇭' },
    { code: 'AR', name: 'Arabic', flag: '🇸🇦' },
];

export function EmergencyPhrases() {
    const navigate = useNavigate();
    const [selectedCountry, setSelectedCountry] = useState('FR');
    const [phrases, setPhrases] = useState<EmergencyPhrase[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [speakingPhrase, setSpeakingPhrase] = useState<string | null>(null);

    // Translation State
    const [customText, setCustomText] = useState('');
    const [translatedText, setTranslatedText] = useState('');
    const [isTranslating, setIsTranslating] = useState(false);

    useEffect(() => {
        fetchPhrases(selectedCountry);
        setTranslatedText(''); // Clear translation on country change
    }, [selectedCountry]);

    const fetchPhrases = async (countryCode: string) => {
        setIsLoading(true);
        try {
            const res = await fetch(`/api/v1/emergency/phrases/${countryCode}`);
            if (res.ok) {
                const data = await res.json();
                setPhrases(data.phrases || []);
            } else {
                setPhrases(getLocalPhrases(countryCode));
            }
        } catch (e) {
            setPhrases(getLocalPhrases(countryCode));
        } finally {
            setIsLoading(false);
        }
    };

    const handleTranslate = async () => {
        if (!customText.trim()) return;
        setIsTranslating(true);
        try {
            // Map country code to language code (simple)
            const langMap: { [key: string]: string } = {
                'FR': 'fr', 'DE': 'de', 'ES': 'es', 'JP': 'ja',
                'CN': 'zh', 'TH': 'th', 'AR': 'ar'
            };
            const target = langMap[selectedCountry] || 'en';

            const res = await fetch('/api/v1/external/translate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: customText, target_lang: target })
            });
            const data = await res.json();
            setTranslatedText(data.translated_text);
        } catch (e) {
            console.error("Translation failed", e);
        } finally {
            setIsTranslating(false);
        }
    };

    const getLocalPhrases = (countryCode: string): EmergencyPhrase[] => {
        const fallback: { [key: string]: EmergencyPhrase[] } = {
            FR: [
                { key: 'help', english: 'Help!', local: 'Au secours!', phonetic: 'oh suh-KOOR' },
                { key: 'police', english: 'Call the police!', local: 'Appelez la police!', phonetic: 'ah-puh-LAY lah poh-LEES' },
                { key: 'doctor', english: 'I need a doctor.', local: "J'ai besoin d'un médecin.", phonetic: 'zhay buh-ZWAN duhn may-duh-SAN' },
                { key: 'hurt', english: "I'm hurt.", local: 'Je suis blessé.', phonetic: 'zhuh swee bleh-SAY' },
            ],
            DE: [
                { key: 'help', english: 'Help!', local: 'Hilfe!', phonetic: 'HIL-fuh' },
                { key: 'police', english: 'Call the police!', local: 'Rufen Sie die Polizei!', phonetic: 'ROO-fen zee dee po-li-TSAI' },
            ],
        };
        return fallback[countryCode] || fallback['FR'];
    };

    const speakPhrase = (text: string) => {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(text);
            const langMap: { [key: string]: string } = {
                FR: 'fr-FR', DE: 'de-DE', ES: 'es-ES', JP: 'ja-JP',
                CN: 'zh-CN', TH: 'th-TH', AR: 'ar-SA',
            };
            utterance.lang = langMap[selectedCountry] || 'en-US';
            utterance.rate = 0.8;
            window.speechSynthesis.speak(utterance);
        }
    };

    return (
        <div className="phrases-page">
            <div className="page-header">
                <button className="back-button" onClick={() => navigate('/emergency')}>
                    <ArrowLeft size={24} />
                </button>
                <h1>Emergency Phrases</h1>
            </div>

            <div className="language-selector">
                <Globe size={20} />
                <select
                    value={selectedCountry}
                    onChange={(e) => setSelectedCountry(e.target.value)}
                >
                    {SUPPORTED_COUNTRIES.map((country) => (
                        <option key={country.code} value={country.code}>
                            {country.flag} {country.name}
                        </option>
                    ))}
                </select>
            </div>

            {/* Translation Input */}
            <div className="translation-widget premium-card" style={{ margin: '20px', padding: '15px', background: '#f8fafc', borderRadius: '12px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
                    <Languages size={20} color="#2563eb" />
                    <h3 style={{ margin: 0, fontSize: '1rem', color: '#1e293b' }}>Instant Translator</h3>
                </div>
                <div className="input-row" style={{ display: 'flex', gap: '10px' }}>
                    <input
                        type="text"
                        placeholder="Type anything to translate..."
                        value={customText}
                        onChange={(e) => setCustomText(e.target.value)}
                        style={{ flex: 1, padding: '10px', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '1rem' }}
                        onKeyDown={(e) => e.key === 'Enter' && handleTranslate()}
                    />
                    <button
                        onClick={handleTranslate}
                        disabled={isTranslating}
                        style={{ padding: '0 20px', background: '#2563eb', color: 'white', border: 'none', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
                    >
                        {isTranslating ? '...' : <Send size={18} />}
                    </button>
                </div>
                {translatedText && (
                    <div className="translation-result" style={{ marginTop: '15px', paddingTop: '15px', borderTop: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: '1.2rem', fontWeight: 'bold', color: '#0f172a', marginBottom: '5px' }}>{translatedText}</div>
                        <button
                            onClick={() => speakPhrase(translatedText)}
                            style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '5px', fontSize: '0.9rem' }}
                        >
                            <Volume2 size={16} /> Speak
                        </button>
                    </div>
                )}
            </div>

            <div className="info-banner">
                <Volume2 size={20} />
                <p>Tap speaker to hear pronunciation.</p>
            </div>

            {isLoading ? (
                <div className="loading-state">Loading phrases...</div>
            ) : (
                <div className="phrases-list">
                    {phrases.map((phrase) => (
                        <div key={phrase.key} className="phrase-card">
                            <div className="phrase-content">
                                <div className="phrase-english">{phrase.english}</div>
                                <div className="phrase-local">{phrase.local}</div>
                                {phrase.phonetic && <div className="phrase-phonetic">{phrase.phonetic}</div>}
                            </div>
                            <button
                                className={`speak-button ${speakingPhrase === phrase.key ? 'speaking' : ''}`}
                                onClick={() => {
                                    setSpeakingPhrase(phrase.key);
                                    speakPhrase(phrase.local);
                                    setTimeout(() => setSpeakingPhrase(null), 2000);
                                }}
                            >
                                <Volume2 size={24} />
                            </button>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
