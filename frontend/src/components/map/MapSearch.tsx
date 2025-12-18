import { useState, useRef } from 'react';
import { Search, X, MapPin } from 'lucide-react';
import './MapSearch.css';

interface MapSearchProps {
    onResultSelect: (result: { lat: number; lng: number; name: string }) => void;
}

interface SearchResult {
    id: string;
    name: string;
    description: string;
    lat: number;
    lng: number;
}

export function MapSearch({ onResultSelect }: MapSearchProps) {
    const [query, setQuery] = useState('');
    const [results, setResults] = useState<SearchResult[]>([]);
    const [isOpen, setIsOpen] = useState(false);
    const inputRef = useRef<HTMLInputElement>(null);

    const handleSearch = async (value: string) => {
        setQuery(value);

        if (value.length < 2) {
            setResults([]);
            return;
        }

        // Mock search - would use Mapbox Geocoding API
        const mockResults: SearchResult[] = [
            { id: '1', name: value + ' - City Center', description: 'France', lat: 48.8566, lng: 2.3522 },
            { id: '2', name: value + ' Airport', description: 'International Airport', lat: 49.0097, lng: 2.5479 },
        ];

        setResults(mockResults);
        setIsOpen(true);
    };

    const handleSelect = (result: SearchResult) => {
        onResultSelect({ lat: result.lat, lng: result.lng, name: result.name });
        setQuery(result.name);
        setResults([]);
        setIsOpen(false);
    };

    const handleClear = () => {
        setQuery('');
        setResults([]);
        setIsOpen(false);
        inputRef.current?.focus();
    };

    return (
        <div className="map-search">
            <div className="search-box">
                <Search size={18} className="search-icon" />
                <input
                    ref={inputRef}
                    type="text"
                    value={query}
                    onChange={(e) => handleSearch(e.target.value)}
                    placeholder="Search locations..."
                    onFocus={() => results.length > 0 && setIsOpen(true)}
                />
                {query && (
                    <button className="clear-btn" onClick={handleClear}>
                        <X size={16} />
                    </button>
                )}
            </div>

            {isOpen && results.length > 0 && (
                <div className="search-results">
                    {results.map((result) => (
                        <button
                            key={result.id}
                            className="search-result"
                            onClick={() => handleSelect(result)}
                        >
                            <MapPin size={16} />
                            <div className="result-text">
                                <span className="result-name">{result.name}</span>
                                <span className="result-desc">{result.description}</span>
                            </div>
                        </button>
                    ))}
                </div>
            )}
        </div>
    );
}
