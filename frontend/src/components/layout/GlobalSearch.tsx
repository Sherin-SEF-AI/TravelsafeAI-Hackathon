import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { X, Search, MapPin, Plane, Book, Clock, ArrowRight } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import './GlobalSearch.css';

interface GlobalSearchProps {
    onClose: () => void;
}

interface SearchResult {
    id: string;
    type: 'destination' | 'trip' | 'cultural' | 'alert';
    title: string;
    subtitle: string;
    icon: React.ReactNode;
}

export function GlobalSearch({ onClose }: GlobalSearchProps) {
    const { t } = useTranslation();
    const navigate = useNavigate();
    const [query, setQuery] = useState('');
    const [results, setResults] = useState<SearchResult[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [recentSearches] = useState<string[]>(['Tokyo', 'Paris safety', 'cultural guide Saudi Arabia']);
    const inputRef = useRef<HTMLInputElement>(null);

    useEffect(() => {
        inputRef.current?.focus();
    }, []);

    useEffect(() => {
        if (!query.trim()) {
            setResults([]);
            return;
        }

        const searchTimeout = setTimeout(async () => {
            setIsLoading(true);

            // Mock search results - would hit API
            const mockResults: SearchResult[] = [
                {
                    id: '1',
                    type: 'destination',
                    title: `${query} - Safety Overview`,
                    subtitle: 'View safety score and details',
                    icon: <MapPin size={18} />,
                },
                {
                    id: '2',
                    type: 'cultural',
                    title: `Cultural guide for ${query}`,
                    subtitle: 'Customs, etiquette, and tips',
                    icon: <Book size={18} />,
                },
                {
                    id: '3',
                    type: 'trip',
                    title: `Plan trip to ${query}`,
                    subtitle: 'Create a new trip',
                    icon: <Plane size={18} />,
                },
            ];

            setResults(mockResults);
            setIsLoading(false);
        }, 300);

        return () => clearTimeout(searchTimeout);
    }, [query]);

    const handleResultClick = (result: SearchResult) => {
        switch (result.type) {
            case 'destination':
                navigate(`/?search=${encodeURIComponent(query)}`);
                break;
            case 'trip':
                navigate('/trips?new=true');
                break;
            case 'cultural':
                navigate(`/guide?country=${encodeURIComponent(query)}`);
                break;
            case 'alert':
                navigate('/alerts');
                break;
        }
        onClose();
    };

    const handleRecentClick = (term: string) => {
        setQuery(term);
    };

    const getTypeLabel = (type: SearchResult['type']) => {
        switch (type) {
            case 'destination': return 'Destinations';
            case 'trip': return 'Trips';
            case 'cultural': return 'Cultural Guide';
            case 'alert': return 'Alerts';
        }
    };

    // Group results by type
    const groupedResults = results.reduce((acc, result) => {
        if (!acc[result.type]) acc[result.type] = [];
        acc[result.type].push(result);
        return acc;
    }, {} as Record<string, SearchResult[]>);

    return (
        <div className="global-search-overlay" onClick={onClose}>
            <div className="global-search-container" onClick={(e) => e.stopPropagation()}>
                <div className="search-header">
                    <div className="search-input-wrapper">
                        <Search size={20} className="search-icon" />
                        <input
                            ref={inputRef}
                            type="text"
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            placeholder={t('common.search')}
                            className="search-input"
                        />
                        {query && (
                            <button className="clear-button" onClick={() => setQuery('')}>
                                <X size={18} />
                            </button>
                        )}
                    </div>
                    <button className="close-button" onClick={onClose}>
                        {t('common.cancel')}
                    </button>
                </div>

                <div className="search-content">
                    {!query && recentSearches.length > 0 && (
                        <div className="recent-searches">
                            <h3><Clock size={16} /> Recent Searches</h3>
                            <ul>
                                {recentSearches.map((term, index) => (
                                    <li key={index} onClick={() => handleRecentClick(term)}>
                                        <Clock size={14} />
                                        <span>{term}</span>
                                        <ArrowRight size={14} />
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}

                    {isLoading && (
                        <div className="search-loading">
                            <div className="loading-spinner" />
                            <span>Searching...</span>
                        </div>
                    )}

                    {query && !isLoading && results.length === 0 && (
                        <div className="no-results">
                            <p>No results found for "{query}"</p>
                            <p className="suggestion">Try searching for a city, country, or topic</p>
                        </div>
                    )}

                    {Object.entries(groupedResults).map(([type, typeResults]) => (
                        <div key={type} className="result-group">
                            <h3>{getTypeLabel(type as SearchResult['type'])}</h3>
                            <ul>
                                {typeResults.map((result) => (
                                    <li key={result.id} onClick={() => handleResultClick(result)}>
                                        <div className="result-icon">{result.icon}</div>
                                        <div className="result-text">
                                            <span className="result-title">{result.title}</span>
                                            <span className="result-subtitle">{result.subtitle}</span>
                                        </div>
                                        <ArrowRight size={16} className="result-arrow" />
                                    </li>
                                ))}
                            </ul>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
