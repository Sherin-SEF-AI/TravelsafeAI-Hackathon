import { useState, useEffect } from 'react';
import {
    Laptop,
    Globe,
    DollarSign,
    Clock,
    CheckCircle,
    TrendingUp,
    Loader2,
    ExternalLink
} from 'lucide-react';
import './Visa.css';

interface DigitalNomadVisa {
    country: string;
    country_code: string;
    visa_name: string;
    duration_months: number;
    cost_usd: number;
    income_requirement_usd: number;
    requirements: string[];
    processing_time: string;
    tax_info: string;
    renewable: boolean;
}

export function DigitalNomadVisas() {
    const [visas, setVisas] = useState<DigitalNomadVisa[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [selectedVisa, setSelectedVisa] = useState<DigitalNomadVisa | null>(null);
    const [sortBy, setSortBy] = useState<'cost' | 'income' | 'duration'>('income');

    useEffect(() => {
        fetchVisas();
    }, []);

    const fetchVisas = async () => {
        try {
            const res = await fetch('/api/v1/visa/digital-nomad');
            if (res.ok) {
                const data = await res.json();
                setVisas(data.digital_nomad_visas || []);
            }
        } catch (e) {
            console.error('Failed to fetch digital nomad visas:', e);
        } finally {
            setIsLoading(false);
        }
    };

    const sortedVisas = [...visas].sort((a, b) => {
        switch (sortBy) {
            case 'cost': return a.cost_usd - b.cost_usd;
            case 'income': return a.income_requirement_usd - b.income_requirement_usd;
            case 'duration': return b.duration_months - a.duration_months;
            default: return 0;
        }
    });

    return (
        <div className="visa-page">
            <div className="visa-header nomad-header">
                <div className="header-content">
                    <Laptop size={32} className="header-icon" />
                    <div>
                        <h1>Digital Nomad Visas</h1>
                        <p>Work remotely from anywhere in the world</p>
                    </div>
                </div>
            </div>

            <div className="sort-bar">
                <span>Sort by:</span>
                <button
                    className={`sort-btn ${sortBy === 'income' ? 'active' : ''}`}
                    onClick={() => setSortBy('income')}
                >
                    <DollarSign size={16} />
                    Income Requirement
                </button>
                <button
                    className={`sort-btn ${sortBy === 'cost' ? 'active' : ''}`}
                    onClick={() => setSortBy('cost')}
                >
                    <TrendingUp size={16} />
                    Visa Cost
                </button>
                <button
                    className={`sort-btn ${sortBy === 'duration' ? 'active' : ''}`}
                    onClick={() => setSortBy('duration')}
                >
                    <Clock size={16} />
                    Duration
                </button>
            </div>

            {isLoading ? (
                <div className="loading-state">
                    <Loader2 size={32} className="spin" />
                    <p>Loading digital nomad visa options...</p>
                </div>
            ) : (
                <div className="nomad-grid">
                    {sortedVisas.map((visa) => (
                        <div
                            key={visa.country_code}
                            className="nomad-card"
                            onClick={() => setSelectedVisa(visa)}
                        >
                            <div className="nomad-card-header">
                                <div className="country-flag">
                                    {getFlagEmoji(visa.country_code)}
                                </div>
                                <div>
                                    <h3>{visa.country}</h3>
                                    <span className="visa-name">{visa.visa_name}</span>
                                </div>
                            </div>

                            <div className="nomad-stats">
                                <div className="nomad-stat">
                                    <DollarSign size={16} />
                                    <span>${visa.income_requirement_usd}/mo min</span>
                                </div>
                                <div className="nomad-stat">
                                    <Clock size={16} />
                                    <span>{visa.duration_months} months</span>
                                </div>
                                <div className="nomad-stat">
                                    <Globe size={16} />
                                    <span>${visa.cost_usd} fee</span>
                                </div>
                            </div>

                            <div className="nomad-features">
                                {visa.renewable && (
                                    <span className="feature-tag green">Renewable</span>
                                )}
                                <span className="feature-tag">{visa.processing_time}</span>
                            </div>

                            <div className="tax-info">
                                <TrendingUp size={14} />
                                <span>{visa.tax_info}</span>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Detail Modal */}
            {selectedVisa && (
                <div className="modal-overlay" onClick={() => setSelectedVisa(null)}>
                    <div className="modal nomad-modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <div className="country-flag large">
                                {getFlagEmoji(selectedVisa.country_code)}
                            </div>
                            <div>
                                <h2>{selectedVisa.country}</h2>
                                <p>{selectedVisa.visa_name}</p>
                            </div>
                        </div>

                        <div className="modal-stats">
                            <div className="stat-box">
                                <span className="stat-label">Monthly Income</span>
                                <span className="stat-value">${selectedVisa.income_requirement_usd.toLocaleString()}</span>
                            </div>
                            <div className="stat-box">
                                <span className="stat-label">Duration</span>
                                <span className="stat-value">{selectedVisa.duration_months} months</span>
                            </div>
                            <div className="stat-box">
                                <span className="stat-label">Visa Cost</span>
                                <span className="stat-value">${selectedVisa.cost_usd}</span>
                            </div>
                            <div className="stat-box">
                                <span className="stat-label">Processing</span>
                                <span className="stat-value">{selectedVisa.processing_time}</span>
                            </div>
                        </div>

                        <div className="requirements-section">
                            <h3>Requirements</h3>
                            <ul>
                                {selectedVisa.requirements.map((req, i) => (
                                    <li key={i}>
                                        <CheckCircle size={16} />
                                        {req}
                                    </li>
                                ))}
                            </ul>
                        </div>

                        <div className="tax-section">
                            <h3>Tax Information</h3>
                            <p>{selectedVisa.tax_info}</p>
                        </div>

                        <div className="modal-actions">
                            <button className="btn btn-secondary" onClick={() => setSelectedVisa(null)}>
                                Close
                            </button>
                            <button
                                className="btn btn-primary"
                                onClick={() => window.location.href = `/visa/documents?dest=${selectedVisa.country_code}&nat=US`}
                            >
                                <ExternalLink size={18} />
                                Apply Now
                            </button>
                        </div>
                    </div>
                </div>
            )}

            <div className="info-section">
                <h3>Why Digital Nomad Visas?</h3>
                <div className="benefits-grid">
                    <div className="benefit">
                        <div className="benefit-icon">🌍</div>
                        <h4>Legal Remote Work</h4>
                        <p>Work legally while living abroad</p>
                    </div>
                    <div className="benefit">
                        <div className="benefit-icon">💰</div>
                        <h4>Tax Benefits</h4>
                        <p>Many countries offer favorable tax rates</p>
                    </div>
                    <div className="benefit">
                        <div className="benefit-icon">🏠</div>
                        <h4>Extended Stay</h4>
                        <p>Stay 1-5 years, not just 90 days</p>
                    </div>
                    <div className="benefit">
                        <div className="benefit-icon">✈️</div>
                        <h4>Travel Freedom</h4>
                        <p>Often includes travel within region</p>
                    </div>
                </div>
            </div>
        </div>
    );
}

function getFlagEmoji(countryCode: string): string {
    const flags: Record<string, string> = {
        'PT': '🇵🇹',
        'ES': '🇪🇸',
        'DE': '🇩🇪',
        'AE': '🇦🇪',
        'TH': '🇹🇭',
        'ID': '🇮🇩',
        'HR': '🇭🇷',
        'EE': '🇪🇪',
        'MX': '🇲🇽',
        'BR': '🇧🇷',
    };
    return flags[countryCode] || '🌍';
}
