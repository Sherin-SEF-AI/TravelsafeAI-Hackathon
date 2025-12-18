import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
    Building2,
    MapPin,
    Phone,
    Mail,
    Globe,
    Clock,
    Calendar,
    Search,
    Loader2
} from 'lucide-react';
import './Visa.css';

interface Embassy {
    name: string;
    city: string;
    address: string;
    phone: string;
    email: string;
    website: string;
    hours: string;
    services: string[];
    appointment_required: boolean;
    appointment_url: string | null;
}

interface EmbassyResult {
    country_for: string;
    country_in: string;
    embassies: Embassy[];
    total: number;
    message?: string;
    search_tip?: string;
}

export function EmbassyFinder() {
    const [searchParams] = useSearchParams();
    const [countryFor, setCountryFor] = useState(searchParams.get('country') || '');
    const [countryIn, setCountryIn] = useState(searchParams.get('in') || '');
    const [isLoading, setIsLoading] = useState(false);
    const [result, setResult] = useState<EmbassyResult | null>(null);

    const searchEmbassies = async () => {
        if (!countryFor || !countryIn) return;

        setIsLoading(true);
        try {
            const res = await fetch(`/api/v1/visa/embassies?country_for=${countryFor}&country_in=${countryIn}`);
            if (res.ok) {
                const data = await res.json();
                setResult(data);
            }
        } catch (e) {
            console.error('Failed to search embassies:', e);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="visa-page">
            <div className="visa-header embassy-header">
                <div className="header-content">
                    <Building2 size={32} className="header-icon" />
                    <div>
                        <h1>Embassy & Consulate Finder</h1>
                        <p>Find visa application centers near you</p>
                    </div>
                </div>
            </div>

            <div className="visa-form-card">
                <div className="form-row">
                    <div className="form-group">
                        <label>
                            <Globe size={16} />
                            Embassy Of
                        </label>
                        <select
                            value={countryFor}
                            onChange={(e) => setCountryFor(e.target.value)}
                            className="select-input"
                        >
                            <option value="">Select country</option>
                            <option value="US">United States</option>
                            <option value="UK">United Kingdom</option>
                            <option value="SCHENGEN">Schengen / EU</option>
                            <option value="CA">Canada</option>
                            <option value="AU">Australia</option>
                            <option value="JP">Japan</option>
                        </select>
                    </div>

                    <div className="form-group">
                        <label>
                            <MapPin size={16} />
                            Located In
                        </label>
                        <select
                            value={countryIn}
                            onChange={(e) => setCountryIn(e.target.value)}
                            className="select-input"
                        >
                            <option value="">Select your location</option>
                            <option value="IN">India</option>
                            <option value="US">United States</option>
                            <option value="UK">United Kingdom</option>
                        </select>
                    </div>
                </div>

                <button
                    className="btn btn-primary check-btn"
                    onClick={searchEmbassies}
                    disabled={isLoading || !countryFor || !countryIn}
                >
                    {isLoading ? (
                        <>
                            <Loader2 size={20} className="spin" />
                            Searching...
                        </>
                    ) : (
                        <>
                            <Search size={20} />
                            Find Embassies
                        </>
                    )}
                </button>
            </div>

            {result && (
                <div className="embassy-results">
                    <h3>
                        {result.country_for} Embassies in {result.country_in}
                        <span className="result-count">({result.total} found)</span>
                    </h3>

                    {result.embassies.length === 0 ? (
                        <div className="no-results">
                            <Building2 size={48} />
                            <p>{result.message}</p>
                            {result.search_tip && (
                                <span className="search-tip">{result.search_tip}</span>
                            )}
                        </div>
                    ) : (
                        <div className="embassy-list">
                            {result.embassies.map((embassy, i) => (
                                <div key={i} className="embassy-card">
                                    <div className="embassy-header">
                                        <h4>{embassy.name}</h4>
                                        <span className="city-badge">
                                            <MapPin size={14} />
                                            {embassy.city}
                                        </span>
                                    </div>

                                    <div className="embassy-details">
                                        <div className="detail-row">
                                            <MapPin size={16} />
                                            <span>{embassy.address}</span>
                                        </div>
                                        <div className="detail-row">
                                            <Phone size={16} />
                                            <a href={`tel:${embassy.phone}`}>{embassy.phone}</a>
                                        </div>
                                        <div className="detail-row">
                                            <Mail size={16} />
                                            <a href={`mailto:${embassy.email}`}>{embassy.email}</a>
                                        </div>
                                        <div className="detail-row">
                                            <Clock size={16} />
                                            <span>{embassy.hours}</span>
                                        </div>
                                    </div>

                                    <div className="embassy-services">
                                        <h5>Services</h5>
                                        <div className="service-tags">
                                            {embassy.services.map((service, j) => (
                                                <span key={j} className="service-tag">{service}</span>
                                            ))}
                                        </div>
                                    </div>

                                    <div className="embassy-actions">
                                        <a
                                            href={embassy.website}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="btn btn-secondary"
                                        >
                                            <Globe size={16} />
                                            Website
                                        </a>
                                        {embassy.appointment_required && (
                                            <a
                                                href={embassy.appointment_url || embassy.website}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                className="btn btn-primary"
                                            >
                                                <Calendar size={16} />
                                                Book Appointment
                                            </a>
                                        )}
                                    </div>

                                    {embassy.appointment_required && (
                                        <div className="appointment-notice">
                                            <Calendar size={14} />
                                            Appointment required for visa applications
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            )}

            <div className="tips-card">
                <h3>Embassy Visit Tips</h3>
                <ul>
                    <li>📅 Book appointments well in advance (2-4 weeks)</li>
                    <li>📄 Bring all required documents + copies</li>
                    <li>📱 No electronics allowed in most embassies</li>
                    <li>⏰ Arrive 15-30 minutes early</li>
                    <li>👔 Dress professionally for interviews</li>
                </ul>
            </div>
        </div>
    );
}
