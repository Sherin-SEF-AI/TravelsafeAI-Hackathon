import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ThumbsUp, Send, Brain, Filter, MapPin, ShieldAlert } from 'lucide-react';
import './ScamDatabase.css';

interface ScamReport {
    id: string;
    type: string;
    title: string;
    description: string;
    location: string;
    country_code: string;
    votes: number;
    verified: boolean;
    timestamp: string;
}

interface ScamType {
    id: string;
    label: string;
    icon: string;
}

interface AIAnalysis {
    total_reports: number;
    patterns: { type: string; count: number; percentage: number }[];
    insights: string;
}

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export function ScamDatabase() {
    const navigate = useNavigate();
    const [scams, setScams] = useState<ScamReport[]>([]);
    const [types, setTypes] = useState<ScamType[]>([]);
    const [filter, setFilter] = useState<string>('');
    const [analysis, setAnalysis] = useState<AIAnalysis | null>(null);
    const [showReport, setShowReport] = useState(false);
    const [analyzing, setAnalyzing] = useState(false);

    // Report form
    const [reportType, setReportType] = useState('other');
    const [reportTitle, setReportTitle] = useState('');
    const [reportDesc, setReportDesc] = useState('');
    const [reportLocation, setReportLocation] = useState('');

    useEffect(() => {
        fetch(`${API_BASE}/api/v1/scams/types`).then(r => r.json()).then(setTypes);
        loadScams();
    }, []);

    const loadScams = async (typeFilter?: string) => {
        const url = typeFilter
            ? `${API_BASE}/api/v1/scams/list?type=${typeFilter}`
            : `${API_BASE}/api/v1/scams/list`;
        const data = await fetch(url).then(r => r.json());
        setScams(data);
    };

    const handleFilter = (type: string) => {
        setFilter(type);
        loadScams(type || undefined);
    };

    const handleVote = async (id: string) => {
        await fetch(`${API_BASE}/api/v1/scams/vote/${id}`, { method: 'POST' });
        loadScams(filter || undefined);
    };

    const handleAnalyze = async () => {
        setAnalyzing(true);
        try {
            const data = await fetch(`${API_BASE}/api/v1/scams/analyze`).then(r => r.json());
            setAnalysis(data);
        } finally {
            setAnalyzing(false);
        }
    };

    const handleSubmitReport = async () => {
        if (!reportTitle || !reportDesc) return;

        await fetch(`${API_BASE}/api/v1/scams/report`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                type: reportType,
                title: reportTitle,
                description: reportDesc,
                location: reportLocation || 'Unknown',
                country_code: 'XX'
            })
        });

        setShowReport(false);
        setReportTitle('');
        setReportDesc('');
        setReportLocation('');
        loadScams();
    };

    const getTypeEmoji = (type: string) => {
        const map: Record<string, string> = {
            taxi: '🚕', atm: '💳', street: '🚶', restaurant: '🍽️',
            fake: '👮', hotel: '🏨', tour: '🎫', online: '💻', other: '❓'
        };
        return map[type] || '❓';
    };

    return (
        <div className="scam-page">
            <header className="scam-header">
                <button className="back-btn" onClick={() => navigate(-1)}>
                    <ArrowLeft size={20} />
                </button>
                <div>
                    <h1>🕵️ Scam Pattern Database</h1>
                    <p>Crowdsourced reports with AI detection</p>
                </div>
            </header>

            {/* Actions Bar */}
            <div className="actions-bar">
                <button className="action-btn primary" onClick={() => setShowReport(true)}>
                    <ShieldAlert size={18} /> Report Scam
                </button>
                <button className="action-btn ai" onClick={handleAnalyze} disabled={analyzing}>
                    <Brain size={18} /> {analyzing ? 'Analyzing...' : 'AI Analysis'}
                </button>
            </div>

            {/* AI Analysis Panel */}
            {analysis && (
                <div className="ai-panel">
                    <div className="ai-header">
                        <Brain size={24} />
                        <h3>AI Pattern Analysis</h3>
                    </div>
                    <div className="ai-stats">
                        <div className="stat">
                            <span className="stat-value">{analysis.total_reports}</span>
                            <span className="stat-label">Reports</span>
                        </div>
                        {analysis.patterns.slice(0, 3).map((p, i) => (
                            <div key={i} className="stat">
                                <span className="stat-value">{p.percentage}%</span>
                                <span className="stat-label">{getTypeEmoji(p.type)} {p.type}</span>
                            </div>
                        ))}
                    </div>
                    <div className="ai-insights">
                        <p>{analysis.insights}</p>
                    </div>
                    <button className="close-btn" onClick={() => setAnalysis(null)}>×</button>
                </div>
            )}

            {/* Filters */}
            <div className="filters">
                <Filter size={16} />
                <button
                    className={`filter-chip ${!filter ? 'active' : ''}`}
                    onClick={() => handleFilter('')}
                >All</button>
                {types.slice(0, 5).map(t => (
                    <button
                        key={t.id}
                        className={`filter-chip ${filter === t.id ? 'active' : ''}`}
                        onClick={() => handleFilter(t.id)}
                    >{t.label}</button>
                ))}
            </div>

            {/* Scam List */}
            <div className="scam-list">
                {scams.map(scam => (
                    <div key={scam.id} className={`scam-card ${scam.verified ? 'verified' : ''}`}>
                        <div className="scam-type">{getTypeEmoji(scam.type)}</div>
                        <div className="scam-content">
                            <div className="scam-title">
                                {scam.title}
                                {scam.verified && <span className="badge verified">✓ Verified</span>}
                            </div>
                            <p className="scam-desc">{scam.description}</p>
                            <div className="scam-meta">
                                <span><MapPin size={14} /> {scam.location}</span>
                                <span>{new Date(scam.timestamp).toLocaleDateString()}</span>
                            </div>
                        </div>
                        <button className="vote-btn" onClick={() => handleVote(scam.id)}>
                            <ThumbsUp size={16} />
                            <span>{scam.votes}</span>
                        </button>
                    </div>
                ))}
            </div>

            {/* Report Modal */}
            {showReport && (
                <div className="modal-overlay" onClick={() => setShowReport(false)}>
                    <div className="modal" onClick={e => e.stopPropagation()}>
                        <h2>🚨 Report a Scam</h2>
                        <select value={reportType} onChange={e => setReportType(e.target.value)}>
                            {types.map(t => (
                                <option key={t.id} value={t.id}>{t.label}</option>
                            ))}
                        </select>
                        <input
                            placeholder="Title (e.g., 'Fake Taxi Driver')"
                            value={reportTitle}
                            onChange={e => setReportTitle(e.target.value)}
                        />
                        <textarea
                            placeholder="Describe what happened..."
                            value={reportDesc}
                            onChange={e => setReportDesc(e.target.value)}
                        />
                        <input
                            placeholder="Location (City, Country)"
                            value={reportLocation}
                            onChange={e => setReportLocation(e.target.value)}
                        />
                        <div className="modal-actions">
                            <button className="cancel-btn" onClick={() => setShowReport(false)}>Cancel</button>
                            <button className="submit-btn" onClick={handleSubmitReport}>
                                <Send size={16} /> Submit Report
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
