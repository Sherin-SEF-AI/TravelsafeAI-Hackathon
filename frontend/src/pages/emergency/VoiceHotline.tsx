import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Volume2, AlertTriangle, Shield, Ambulance, Flame } from 'lucide-react';
import './VoiceHotline.css';

interface EmergencyData {
    country: string;
    flag: string;
    police: string;
    ambulance: string;
    fire: string;
    phrases: {
        help: { text: string; lang: string };
        ambulance: { text: string; lang: string };
        fire: { text: string; lang: string };
    };
}

interface Country {
    code: string;
    name: string;
    flag: string;
}

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export function VoiceHotline() {
    const navigate = useNavigate();
    const [countries, setCountries] = useState<Country[]>([]);
    const [selectedCode, setSelectedCode] = useState('US');
    const [data, setData] = useState<EmergencyData | null>(null);
    const [speaking, setSpeaking] = useState<string | null>(null);
    const [sosActive, setSosActive] = useState(false);

    useEffect(() => {
        fetch(`${API_BASE}/api/v1/hotline/countries`)
            .then(r => r.json())
            .then(setCountries)
            .catch(() => { });
    }, []);

    useEffect(() => {
        fetch(`${API_BASE}/api/v1/hotline/${selectedCode}`)
            .then(r => r.json())
            .then(setData)
            .catch(() => { });
    }, [selectedCode]);

    const speak = (text: string, lang: string, key: string) => {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = lang;
            utterance.rate = 0.9;
            utterance.volume = 1;
            setSpeaking(key);
            utterance.onend = () => setSpeaking(null);
            window.speechSynthesis.speak(utterance);
        }
    };

    const triggerSOS = () => {
        setSosActive(true);
        if (data) {
            speak(data.phrases.help.text, data.phrases.help.lang, 'sos');
        }
        // Vibrate if supported
        if ('vibrate' in navigator) {
            navigator.vibrate([200, 100, 200, 100, 200]);
        }
        setTimeout(() => setSosActive(false), 3000);
    };

    return (
        <div className="hotline-page">
            <div className="hotline-overlay"></div>

            <header className="hotline-header">
                <button className="back-btn" onClick={() => navigate(-1)}>
                    <ArrowLeft size={20} />
                </button>
                <h1>🆘 Voice Emergency Hotline</h1>
            </header>

            <div className="country-selector">
                <select value={selectedCode} onChange={e => setSelectedCode(e.target.value)}>
                    {countries.map(c => (
                        <option key={c.code} value={c.code}>{c.flag} {c.name}</option>
                    ))}
                </select>
            </div>

            {/* SOS Button */}
            <div className="sos-container">
                <button
                    className={`sos-button ${sosActive ? 'active' : ''}`}
                    onClick={triggerSOS}
                >
                    <span className="sos-text">SOS</span>
                    <span className="sos-subtitle">Tap for voice alert</span>
                </button>
            </div>

            {data && (
                <>
                    {/* Emergency Numbers */}
                    <div className="numbers-grid">
                        <a href={`tel:${data.police}`} className="number-card police">
                            <Shield size={32} />
                            <span className="number">{data.police}</span>
                            <span className="label">Police</span>
                        </a>
                        <a href={`tel:${data.ambulance}`} className="number-card ambulance">
                            <Ambulance size={32} />
                            <span className="number">{data.ambulance}</span>
                            <span className="label">Ambulance</span>
                        </a>
                        <a href={`tel:${data.fire}`} className="number-card fire">
                            <Flame size={32} />
                            <span className="number">{data.fire}</span>
                            <span className="label">Fire</span>
                        </a>
                    </div>

                    {/* Voice Phrases */}
                    <div className="phrases-section">
                        <h3>🔊 Emergency Phrases</h3>
                        <p className="hint">Tap to speak in local language</p>

                        <div className="phrase-cards">
                            {Object.entries(data.phrases).map(([key, phrase]) => (
                                <button
                                    key={key}
                                    className={`phrase-card ${speaking === key ? 'speaking' : ''}`}
                                    onClick={() => speak(phrase.text, phrase.lang, key)}
                                >
                                    <Volume2 size={20} className={speaking === key ? 'animate-pulse' : ''} />
                                    <div className="phrase-content">
                                        <span className="phrase-label">{key.charAt(0).toUpperCase() + key.slice(1)}</span>
                                        <span className="phrase-text">{phrase.text}</span>
                                    </div>
                                </button>
                            ))}
                        </div>
                    </div>
                </>
            )}

            <div className="safety-tip">
                <AlertTriangle size={16} />
                <span>Stay calm. Your location may be shared with emergency services.</span>
            </div>
        </div>
    );
}
