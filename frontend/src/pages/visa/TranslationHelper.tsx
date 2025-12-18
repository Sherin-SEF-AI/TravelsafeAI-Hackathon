import { useState } from 'react';
import {
    Languages,
    Volume2,
    Copy,
    Check,
    MessageCircle
} from 'lucide-react';
import './Visa.css';

interface Phrase {
    english: string;
    translation: string;
    pronunciation: string;
    category: string;
}

const COMMON_PHRASES: Record<string, Phrase[]> = {
    emergency: [
        { english: "Help!", translation: "¡Ayuda!", pronunciation: "ah-YOO-dah", category: "emergency" },
        { english: "Call the police", translation: "Llame a la policía", pronunciation: "YAH-meh ah lah poh-lee-SEE-ah", category: "emergency" },
        { english: "I need a doctor", translation: "Necesito un médico", pronunciation: "neh-seh-SEE-toh oon MEH-dee-koh", category: "emergency" },
        { english: "Where is the hospital?", translation: "¿Dónde está el hospital?", pronunciation: "DOHN-deh es-TAH el ohs-pee-TAHL", category: "emergency" },
    ],
    visa: [
        { english: "I am here for tourism", translation: "Estoy aquí de turismo", pronunciation: "es-TOY ah-KEE deh too-REES-moh", category: "visa" },
        { english: "Here is my passport", translation: "Aquí está mi pasaporte", pronunciation: "ah-KEE es-TAH mee pah-sah-POR-teh", category: "visa" },
        { english: "I am staying for X days", translation: "Me quedo X días", pronunciation: "meh KEH-doh X DEE-ahs", category: "visa" },
        { english: "Where is immigration?", translation: "¿Dónde está inmigración?", pronunciation: "DOHN-deh es-TAH een-mee-grah-SYOHN", category: "visa" },
    ],
    basic: [
        { english: "Hello", translation: "Hola", pronunciation: "OH-lah", category: "basic" },
        { english: "Thank you", translation: "Gracias", pronunciation: "GRAH-syahs", category: "basic" },
        { english: "Yes / No", translation: "Sí / No", pronunciation: "see / noh", category: "basic" },
        { english: "Excuse me", translation: "Disculpe", pronunciation: "dees-KOOL-peh", category: "basic" },
        { english: "I don't understand", translation: "No entiendo", pronunciation: "noh en-TYEN-doh", category: "basic" },
    ],
};

const LANGUAGES: Record<string, { name: string; flag: string; phrases: Record<string, Phrase[]> }> = {
    es: {
        name: "Spanish",
        flag: "🇪🇸",
        phrases: COMMON_PHRASES,
    },
    fr: {
        name: "French",
        flag: "🇫🇷",
        phrases: {
            emergency: [
                { english: "Help!", translation: "Au secours!", pronunciation: "oh suh-KOOR", category: "emergency" },
                { english: "Call the police", translation: "Appelez la police", pronunciation: "ah-puh-LAY lah poh-LEES", category: "emergency" },
                { english: "I need a doctor", translation: "J'ai besoin d'un médecin", pronunciation: "zhay buh-ZWAH duhn may-duh-SAN", category: "emergency" },
            ],
            visa: [
                { english: "I am here for tourism", translation: "Je suis ici pour le tourisme", pronunciation: "zhuh swee ee-SEE poor luh too-REEZM", category: "visa" },
                { english: "Here is my passport", translation: "Voici mon passeport", pronunciation: "vwah-SEE mohn pahs-POR", category: "visa" },
            ],
            basic: [
                { english: "Hello", translation: "Bonjour", pronunciation: "bohn-ZHOOR", category: "basic" },
                { english: "Thank you", translation: "Merci", pronunciation: "mair-SEE", category: "basic" },
                { english: "Yes / No", translation: "Oui / Non", pronunciation: "wee / nohn", category: "basic" },
                { english: "Excuse me", translation: "Excusez-moi", pronunciation: "ex-kew-ZAY mwah", category: "basic" },
            ],
        },
    },
    de: {
        name: "German",
        flag: "🇩🇪",
        phrases: {
            emergency: [
                { english: "Help!", translation: "Hilfe!", pronunciation: "HILL-fuh", category: "emergency" },
                { english: "Call the police", translation: "Rufen Sie die Polizei", pronunciation: "ROO-fen zee dee poh-lee-TSAI", category: "emergency" },
            ],
            basic: [
                { english: "Hello", translation: "Hallo", pronunciation: "HAH-loh", category: "basic" },
                { english: "Thank you", translation: "Danke", pronunciation: "DAHN-kuh", category: "basic" },
                { english: "Yes / No", translation: "Ja / Nein", pronunciation: "yah / nine", category: "basic" },
            ],
            visa: [],
        },
    },
    ja: {
        name: "Japanese",
        flag: "🇯🇵",
        phrases: {
            emergency: [
                { english: "Help!", translation: "助けて!", pronunciation: "tah-soo-KEH-teh", category: "emergency" },
                { english: "Call the police", translation: "警察を呼んでください", pronunciation: "kei-SAH-tsoo oh YON-deh koo-dah-SAI", category: "emergency" },
            ],
            basic: [
                { english: "Hello", translation: "こんにちは", pronunciation: "kohn-NEE-chee-wah", category: "basic" },
                { english: "Thank you", translation: "ありがとう", pronunciation: "ah-ree-GAH-toh", category: "basic" },
                { english: "Yes / No", translation: "はい / いいえ", pronunciation: "hai / ee-EH", category: "basic" },
                { english: "Excuse me", translation: "すみません", pronunciation: "soo-mee-mah-SEN", category: "basic" },
            ],
            visa: [
                { english: "I am here for tourism", translation: "観光で来ました", pronunciation: "KAHN-koh deh kee-MAH-shee-tah", category: "visa" },
            ],
        },
    },
    hi: {
        name: "Hindi",
        flag: "🇮🇳",
        phrases: {
            emergency: [
                { english: "Help!", translation: "मदद!", pronunciation: "mah-DAHD", category: "emergency" },
                { english: "Call the police", translation: "पुलिस को बुलाओ", pronunciation: "poo-LEES koh boo-LAH-oh", category: "emergency" },
            ],
            basic: [
                { english: "Hello", translation: "नमस्ते", pronunciation: "nah-mah-STAY", category: "basic" },
                { english: "Thank you", translation: "धन्यवाद", pronunciation: "dhan-yah-VAHD", category: "basic" },
                { english: "Yes / No", translation: "हां / नहीं", pronunciation: "haan / nah-HEEN", category: "basic" },
            ],
            visa: [],
        },
    },
    ar: {
        name: "Arabic",
        flag: "🇦🇪",
        phrases: {
            emergency: [
                { english: "Help!", translation: "مساعدة!", pronunciation: "moo-SAH-ah-dah", category: "emergency" },
            ],
            basic: [
                { english: "Hello", translation: "مرحبا", pronunciation: "mahr-HAH-bah", category: "basic" },
                { english: "Thank you", translation: "شكرا", pronunciation: "SHOO-krahn", category: "basic" },
                { english: "Yes / No", translation: "نعم / لا", pronunciation: "nah-AM / lah", category: "basic" },
            ],
            visa: [],
        },
    },
    pt: {
        name: "Portuguese",
        flag: "🇵🇹",
        phrases: {
            emergency: [
                { english: "Help!", translation: "Socorro!", pronunciation: "soh-KOH-roo", category: "emergency" },
                { english: "Call the police", translation: "Chame a polícia", pronunciation: "SHAH-mee ah poh-LEE-syah", category: "emergency" },
            ],
            basic: [
                { english: "Hello", translation: "Olá", pronunciation: "oh-LAH", category: "basic" },
                { english: "Thank you", translation: "Obrigado/a", pronunciation: "oh-bree-GAH-doo", category: "basic" },
                { english: "Yes / No", translation: "Sim / Não", pronunciation: "seem / nowng", category: "basic" },
            ],
            visa: [
                { english: "I am here for tourism", translation: "Estou aqui para turismo", pronunciation: "es-TOH ah-KEE PAH-rah too-REES-moo", category: "visa" },
            ],
        },
    },
};

export function TranslationHelper() {
    const [selectedLanguage, setSelectedLanguage] = useState('es');
    const [selectedCategory, setSelectedCategory] = useState('emergency');
    const [copiedPhrase, setCopiedPhrase] = useState<string | null>(null);

    const currentLanguage = LANGUAGES[selectedLanguage];
    const phrases = currentLanguage?.phrases[selectedCategory] || [];

    const copyToClipboard = (text: string) => {
        navigator.clipboard.writeText(text);
        setCopiedPhrase(text);
        setTimeout(() => setCopiedPhrase(null), 2000);
    };

    const speakPhrase = (text: string) => {
        if ('speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(text);
            const langMap: Record<string, string> = {
                es: 'es-ES', fr: 'fr-FR', de: 'de-DE', ja: 'ja-JP',
                hi: 'hi-IN', ar: 'ar-SA', pt: 'pt-PT'
            };
            utterance.lang = langMap[selectedLanguage] || 'en-US';
            window.speechSynthesis.speak(utterance);
        }
    };

    return (
        <div className="visa-page">
            <div className="visa-header" style={{ background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' }}>
                <div className="header-content">
                    <Languages size={32} className="header-icon" />
                    <div>
                        <h1>Travel Phrase Translator</h1>
                        <p>Essential phrases for visa and travel</p>
                    </div>
                </div>
            </div>

            <div className="visa-form-card">
                <div className="form-row">
                    <div className="form-group">
                        <label>
                            <Languages size={16} />
                            Translate To
                        </label>
                        <select
                            value={selectedLanguage}
                            onChange={(e) => setSelectedLanguage(e.target.value)}
                            className="select-input"
                        >
                            {Object.entries(LANGUAGES).map(([code, lang]) => (
                                <option key={code} value={code}>
                                    {lang.flag} {lang.name}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div className="form-group">
                        <label>
                            <MessageCircle size={16} />
                            Category
                        </label>
                        <select
                            value={selectedCategory}
                            onChange={(e) => setSelectedCategory(e.target.value)}
                            className="select-input"
                        >
                            <option value="emergency">🚨 Emergency</option>
                            <option value="visa">🛂 Visa & Immigration</option>
                            <option value="basic">💬 Basic Phrases</option>
                        </select>
                    </div>
                </div>
            </div>

            <div className="documents-section">
                <h3>{currentLanguage?.flag} {currentLanguage?.name} Phrases</h3>
                <div className="documents-list">
                    {phrases.map((phrase, i) => (
                        <div key={i} className="document-item">
                            <div className="doc-content" style={{ flex: 1 }}>
                                <h4>{phrase.english}</h4>
                                <p style={{ color: '#0d9488', fontWeight: 600, fontSize: '1.1rem' }}>
                                    {phrase.translation}
                                </p>
                                <span style={{ color: '#6b7280', fontSize: '0.85rem', fontStyle: 'italic' }}>
                                    🔊 {phrase.pronunciation}
                                </span>
                            </div>
                            <div style={{ display: 'flex', gap: '8px' }}>
                                <button
                                    className="btn btn-secondary btn-sm"
                                    onClick={() => speakPhrase(phrase.translation)}
                                    title="Listen"
                                >
                                    <Volume2 size={18} />
                                </button>
                                <button
                                    className="btn btn-secondary btn-sm"
                                    onClick={() => copyToClipboard(phrase.translation)}
                                    title="Copy"
                                >
                                    {copiedPhrase === phrase.translation ? (
                                        <Check size={18} style={{ color: '#10b981' }} />
                                    ) : (
                                        <Copy size={18} />
                                    )}
                                </button>
                            </div>
                        </div>
                    ))}
                    {phrases.length === 0 && (
                        <div style={{ padding: '32px', textAlign: 'center', color: '#6b7280' }}>
                            <p>No phrases available for this category in {currentLanguage?.name}.</p>
                        </div>
                    )}
                </div>
            </div>

            <div className="info-cards" style={{ marginTop: '24px' }}>
                {Object.entries(LANGUAGES).map(([code, lang]) => (
                    <div
                        key={code}
                        className="info-card"
                        style={{ cursor: 'pointer' }}
                        onClick={() => setSelectedLanguage(code)}
                    >
                        <div className="info-icon">{lang.flag}</div>
                        <h4>{lang.name}</h4>
                        <p>{lang.phrases.basic?.[0]?.translation || "Hello"}</p>
                    </div>
                ))}
            </div>
        </div>
    );
}
