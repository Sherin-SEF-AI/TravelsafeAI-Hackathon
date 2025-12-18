import { useState, useEffect } from 'react';
import {
    CheckCircle,
    XCircle,
    Clock,
    FileText,
    AlertTriangle,
    ChevronRight,
    Loader2,
    Globe,
    Search
} from 'lucide-react';
import './Visa.css';

interface VisaResult {
    destination: string;
    destination_code: string;
    nationality: string;
    nationality_code: string;
    visa_type: string;
    visa_type_display: string;
    max_stay_days: number;
    requirements: string[];
    processing_time: string;
    cost_usd: number | null;
    notes: string | null;
}

interface Country {
    code: string;
    name: string;
}

export function VisaChecker() {
    const [nationality, setNationality] = useState('');
    const [destination, setDestination] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [result, setResult] = useState<VisaResult | null>(null);
    const [countries, setCountries] = useState<Country[]>([]);
    const [error, setError] = useState('');

    useEffect(() => {
        fetchCountries();
    }, []);

    const fetchCountries = async () => {
        try {
            const res = await fetch('/api/v1/visa/countries');
            if (res.ok) {
                const data = await res.json();
                setCountries(data.countries || []);
            }
        } catch {
            setCountries([
                { code: 'US', name: 'United States' },
                { code: 'UK', name: 'United Kingdom' },
                { code: 'IN', name: 'India' },
                { code: 'DE', name: 'Germany' },
                { code: 'FR', name: 'France' },
                { code: 'JP', name: 'Japan' },
                { code: 'AU', name: 'Australia' },
                { code: 'CA', name: 'Canada' },
                { code: 'AE', name: 'United Arab Emirates' },
                { code: 'SG', name: 'Singapore' },
                { code: 'TH', name: 'Thailand' },
            ]);
        }
    };

    const checkVisa = async () => {
        if (!nationality || !destination) {
            setError('Please select both nationality and destination');
            return;
        }

        setIsLoading(true);
        setError('');
        setResult(null);

        try {
            const url = '/api/v1/visa/check?destination=' + destination + '&nationality=' + nationality;
            const res = await fetch(url);
            if (res.ok) {
                const data = await res.json();
                setResult(data);
            } else {
                setError('Failed to check visa requirements');
            }
        } catch {
            setError('Connection error. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    const getVisaIcon = (visaType: string) => {
        switch (visaType) {
            case 'visa_free': return <CheckCircle className="icon-green" size={32} />;
            case 'e_visa': return <Globe className="icon-blue" size={32} />;
            case 'visa_on_arrival': return <Clock className="icon-yellow" size={32} />;
            case 'visa_required': return <FileText className="icon-orange" size={32} />;
            case 'not_allowed': return <XCircle className="icon-red" size={32} />;
            default: return <Globe size={32} />;
        }
    };

    const getVisaColor = (visaType: string) => {
        switch (visaType) {
            case 'visa_free': return '#10B981';
            case 'e_visa': return '#3B82F6';
            case 'visa_on_arrival': return '#F59E0B';
            case 'visa_required': return '#F97316';
            case 'not_allowed': return '#EF4444';
            default: return '#6B7280';
        }
    };

    const goToDocuments = () => {
        window.location.href = '/visa/documents?dest=' + destination + '&nat=' + nationality;
    };

    const goToEmbassies = () => {
        window.location.href = '/visa/embassies?country=' + destination + '&in=' + nationality;
    };

    return (
        <div className="visa-page">
            <div className="visa-header">
                <div className="header-content">
                    <Globe size={32} className="header-icon" />
                    <div>
                        <h1>Visa Requirements Checker</h1>
                        <p>AI-powered visa eligibility based on your nationality</p>
                    </div>
                </div>
            </div>

            <div className="visa-form-card">
                <div className="form-row">
                    <div className="form-group">
                        <label>
                            <Globe size={16} />
                            Your Nationality
                        </label>
                        <select
                            value={nationality}
                            onChange={(e) => setNationality(e.target.value)}
                            className="select-input"
                        >
                            <option value="">Select your nationality</option>
                            {countries.map(c => (
                                <option key={c.code} value={c.code}>{c.name}</option>
                            ))}
                        </select>
                    </div>

                    <div className="form-group">
                        <label>
                            <Globe size={16} />
                            Destination Country
                        </label>
                        <select
                            value={destination}
                            onChange={(e) => setDestination(e.target.value)}
                            className="select-input"
                        >
                            <option value="">Select destination</option>
                            {countries.map(c => (
                                <option key={c.code} value={c.code}>{c.name}</option>
                            ))}
                        </select>
                    </div>
                </div>

                <button
                    className="btn btn-primary check-btn"
                    onClick={checkVisa}
                    disabled={isLoading}
                >
                    {isLoading ? (
                        <>
                            <Loader2 size={20} className="spin" />
                            Checking...
                        </>
                    ) : (
                        <>
                            <Search size={20} />
                            Check Visa Requirements
                        </>
                    )}
                </button>

                {error && (
                    <div className="error-message">
                        <AlertTriangle size={18} />
                        {error}
                    </div>
                )}
            </div>

            {result && (
                <div className="result-card" style={{ borderTopColor: getVisaColor(result.visa_type) }}>
                    <div className="result-header">
                        {getVisaIcon(result.visa_type)}
                        <div>
                            <h2>{result.visa_type_display}</h2>
                            <p>{result.nationality} → {result.destination}</p>
                        </div>
                    </div>

                    <div className="result-stats">
                        <div className="stat">
                            <span className="stat-label">Max Stay</span>
                            <span className="stat-value">{result.max_stay_days} days</span>
                        </div>
                        <div className="stat">
                            <span className="stat-label">Processing</span>
                            <span className="stat-value">{result.processing_time}</span>
                        </div>
                        {result.cost_usd !== null && (
                            <div className="stat">
                                <span className="stat-label">Cost</span>
                                <span className="stat-value">${result.cost_usd} USD</span>
                            </div>
                        )}
                    </div>

                    <div className="requirements-section">
                        <h3>
                            <FileText size={18} />
                            Requirements
                        </h3>
                        <ul className="requirements-list">
                            {result.requirements.map((req, i) => (
                                <li key={i}>
                                    <ChevronRight size={16} />
                                    {req}
                                </li>
                            ))}
                        </ul>
                    </div>

                    {result.notes && (
                        <div className="notes-section">
                            <AlertTriangle size={18} />
                            <p>{result.notes}</p>
                        </div>
                    )}

                    <div className="action-buttons">
                        <button className="btn btn-secondary" onClick={goToDocuments}>
                            <FileText size={18} />
                            Get Document Checklist
                        </button>
                        <button className="btn btn-secondary" onClick={goToEmbassies}>
                            <Globe size={18} />
                            Find Embassy
                        </button>
                    </div>
                </div>
            )}

            <div className="info-cards">
                <div className="info-card">
                    <div className="info-icon">🛂</div>
                    <h4>Real-Time Data</h4>
                    <p>Updated visa policies from official sources</p>
                </div>
                <div className="info-card">
                    <div className="info-icon">🤖</div>
                    <h4>AI-Powered</h4>
                    <p>Smart recommendations and document checklists</p>
                </div>
                <div className="info-card">
                    <div className="info-icon">🌍</div>
                    <h4>190+ Countries</h4>
                    <p>Comprehensive global coverage</p>
                </div>
            </div>
        </div>
    );
}
