import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
    FileText,
    Check,
    AlertCircle,
    Printer,
    Loader2,
    DollarSign,
    Clock,
    Lightbulb
} from 'lucide-react';
import './Visa.css';

interface Document {
    name: string;
    description: string;
    priority: number;
}

interface Checklist {
    visa_type: string;
    destination: string;
    required_documents: Document[];
    optional_documents: Document[];
    tips: string[];
    estimated_cost_usd: number;
    processing_time: string;
}

export function DocumentAssistant() {
    const [searchParams] = useSearchParams();
    const [destination, setDestination] = useState(searchParams.get('dest') || '');
    const [nationality, setNationality] = useState(searchParams.get('nat') || '');
    const [visaCategory, setVisaCategory] = useState('tourist');
    const [isLoading, setIsLoading] = useState(false);
    const [checklist, setChecklist] = useState<Checklist | null>(null);
    const [checkedItems, setCheckedItems] = useState<Set<string>>(new Set());

    useEffect(() => {
        if (destination && nationality) {
            generateChecklist();
        }
    }, []);

    const generateChecklist = async () => {
        if (!destination || !nationality) return;

        setIsLoading(true);
        try {
            const res = await fetch(
                `/api/v1/visa/documents?destination=${destination}&nationality=${nationality}&visa_category=${visaCategory}`
            );
            if (res.ok) {
                const data = await res.json();
                setChecklist(data);
            }
        } catch (e) {
            console.error('Failed to generate checklist:', e);
        } finally {
            setIsLoading(false);
        }
    };

    const toggleItem = (name: string) => {
        const newChecked = new Set(checkedItems);
        if (newChecked.has(name)) {
            newChecked.delete(name);
        } else {
            newChecked.add(name);
        }
        setCheckedItems(newChecked);
    };

    const printChecklist = () => {
        window.print();
    };

    const progress = checklist
        ? Math.round((checkedItems.size / checklist.required_documents.length) * 100)
        : 0;

    return (
        <div className="visa-page">
            <div className="visa-header">
                <div className="header-content">
                    <FileText size={32} className="header-icon" />
                    <div>
                        <h1>Document Preparation Assistant</h1>
                        <p>AI-generated checklist for your visa application</p>
                    </div>
                </div>
            </div>

            <div className="visa-form-card">
                <div className="form-row">
                    <div className="form-group">
                        <label>Your Nationality</label>
                        <input
                            type="text"
                            placeholder="e.g., IN, US, UK"
                            value={nationality}
                            onChange={(e) => setNationality(e.target.value.toUpperCase())}
                            className="text-input"
                            maxLength={5}
                        />
                    </div>
                    <div className="form-group">
                        <label>Destination</label>
                        <input
                            type="text"
                            placeholder="e.g., US, UK, DE"
                            value={destination}
                            onChange={(e) => setDestination(e.target.value.toUpperCase())}
                            className="text-input"
                            maxLength={5}
                        />
                    </div>
                    <div className="form-group">
                        <label>Visa Category</label>
                        <select
                            value={visaCategory}
                            onChange={(e) => setVisaCategory(e.target.value)}
                            className="select-input"
                        >
                            <option value="tourist">Tourist</option>
                            <option value="business">Business</option>
                            <option value="work">Work</option>
                            <option value="student">Student</option>
                        </select>
                    </div>
                </div>

                <button
                    className="btn btn-primary check-btn"
                    onClick={generateChecklist}
                    disabled={isLoading || !destination || !nationality}
                >
                    {isLoading ? (
                        <>
                            <Loader2 size={20} className="spin" />
                            Generating...
                        </>
                    ) : (
                        <>
                            <FileText size={20} />
                            Generate Checklist
                        </>
                    )}
                </button>
            </div>

            {checklist && (
                <>
                    <div className="progress-card">
                        <div className="progress-header">
                            <h3>Your Progress</h3>
                            <span className="progress-text">{checkedItems.size} of {checklist.required_documents.length} completed</span>
                        </div>
                        <div className="progress-bar">
                            <div className="progress-fill" style={{ width: `${progress}%` }} />
                        </div>
                        <div className="checklist-meta">
                            <div className="meta-item">
                                <DollarSign size={16} />
                                <span>Est. Cost: ${checklist.estimated_cost_usd}</span>
                            </div>
                            <div className="meta-item">
                                <Clock size={16} />
                                <span>Processing: {checklist.processing_time}</span>
                            </div>
                        </div>
                    </div>

                    <div className="documents-section">
                        <div className="section-header">
                            <h3>Required Documents</h3>
                            <button className="btn btn-secondary btn-sm" onClick={printChecklist}>
                                <Printer size={16} />
                                Print
                            </button>
                        </div>

                        <div className="documents-list">
                            {checklist.required_documents.map((doc, i) => (
                                <div
                                    key={i}
                                    className={`document-item ${checkedItems.has(doc.name) ? 'checked' : ''}`}
                                    onClick={() => toggleItem(doc.name)}
                                >
                                    <div className={`checkbox ${checkedItems.has(doc.name) ? 'checked' : ''}`}>
                                        {checkedItems.has(doc.name) && <Check size={14} />}
                                    </div>
                                    <div className="doc-content">
                                        <h4>{doc.name}</h4>
                                        <p>{doc.description}</p>
                                    </div>
                                    <span className={`priority priority-${doc.priority <= 2 ? 'high' : 'normal'}`}>
                                        {doc.priority <= 2 ? 'Required' : 'Important'}
                                    </span>
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="documents-section optional">
                        <h3>Optional Documents (Recommended)</h3>
                        <div className="documents-list">
                            {checklist.optional_documents.map((doc, i) => (
                                <div
                                    key={i}
                                    className={`document-item optional ${checkedItems.has(doc.name) ? 'checked' : ''}`}
                                    onClick={() => toggleItem(doc.name)}
                                >
                                    <div className={`checkbox ${checkedItems.has(doc.name) ? 'checked' : ''}`}>
                                        {checkedItems.has(doc.name) && <Check size={14} />}
                                    </div>
                                    <div className="doc-content">
                                        <h4>{doc.name}</h4>
                                        <p>{doc.description}</p>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="tips-section">
                        <h3>
                            <Lightbulb size={20} />
                            Pro Tips
                        </h3>
                        <ul className="tips-list">
                            {checklist.tips.map((tip, i) => (
                                <li key={i}>
                                    <AlertCircle size={16} />
                                    {tip}
                                </li>
                            ))}
                        </ul>
                    </div>
                </>
            )}
        </div>
    );
}
