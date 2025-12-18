
import { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import {
    Cloud, Sun, Wind, Droplets, ArrowRight, TrendingUp,
    Plane, RefreshCw, Search, Loader2, CloudRain, CloudLightning
} from 'lucide-react';
import { externalApis } from '../../services/externalApis';
import type { WeatherData, FlightInfo } from '../../services/externalApis';
import { useLocation } from '../../context/LocationContext';
import './TravelDashboard.css';

export function TravelDashboard() {
    const { t } = useTranslation();
    const { location: userLocation } = useLocation();

    // State
    const [city, setCity] = useState('');
    const [weather, setWeather] = useState<WeatherData | null>(null);
    const [isLoadingWeather, setIsLoadingWeather] = useState(false);

    const [amount, setAmount] = useState('100');
    const [fromCurrency, setFromCurrency] = useState('USD');
    const [toCurrency, setToCurrency] = useState('EUR');
    const [conversionResult, setConversionResult] = useState<number | null>(null);
    const [isLoadingConversion, setIsLoadingConversion] = useState(false);

    const [flightNumber, setFlightNumber] = useState('');
    const [flightStatus, setFlightStatus] = useState<FlightInfo | null>(null);
    const [isLoadingFlight, setIsLoadingFlight] = useState(false);

    const [news, setNews] = useState<any[]>([]);

    // Initial data load
    useEffect(() => {
        // Load news (mock)
        externalApis.getTravelNews('travel safety').then(articles => {
            setNews(articles);
        });

        // Load weather
        const defaultCity = userLocation?.city || 'London';
        setCity(defaultCity);
        handleWeatherSearch(defaultCity);
    }, [userLocation]);

    const handleWeatherSearch = async (searchCity: string = city) => {
        if (!searchCity) return;
        setIsLoadingWeather(true);
        try {
            const data = await externalApis.getWeather(searchCity);
            setWeather(data);
        } catch (error) {
            console.error('Weather error:', error);
        } finally {
            setIsLoadingWeather(false);
        }
    };

    const handleConvert = async () => {
        if (!amount) return;
        setIsLoadingConversion(true);
        try {
            const res = await externalApis.convertCurrency(parseFloat(amount), fromCurrency, toCurrency);
            setConversionResult(res.result);
        } catch (error) {
            console.error('Conversion error:', error);
        } finally {
            setIsLoadingConversion(false);
        }
    };

    const handleFlightSearch = async () => {
        if (!flightNumber) return;
        setIsLoadingFlight(true);
        try {
            const status = await externalApis.getFlightStatus(flightNumber);
            setFlightStatus(status);
        } catch (error) {
            console.error('Flight error:', error);
        } finally {
            setIsLoadingFlight(false);
        }
    };

    const renderWeatherIcon = (icon: string) => {
        switch (icon) {
            case 'sun': return <Sun size={80} />;
            case 'cloud': return <Cloud size={80} />;
            case 'cloud-rain': return <CloudRain size={80} />;
            case 'cloud-lightning': return <CloudLightning size={80} />;
            default: return <Cloud size={80} />;
        }
    };

    return (
        <div className="travel-dashboard">
            <header className="dashboard-header">
                <h1>{t('dashboard.title', 'Travel Command Center')}</h1>
                <p>{t('dashboard.subtitle', 'Real-time intelligence for your journey')}</p>
            </header>

            <div className="dashboard-grid">
                {/* Weather Widget */}
                <div className="weather-widget premium-card">
                    <div className="weather-header">
                        <h2>{weather ? 'Current Weather' : 'Loading Weather...'}</h2>
                        <div className="input-group">
                            <input
                                type="text"
                                value={city}
                                onChange={(e) => setCity(e.target.value)}
                                placeholder="Search city..."
                                className="input-premium"
                                style={{ background: 'rgba(255,255,255,0.2)', border: 'none', color: 'white' }}
                                onKeyDown={(e) => e.key === 'Enter' && handleWeatherSearch()}
                            />
                            <Search className="input-icon" size={18} style={{ color: 'white', position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', cursor: 'pointer' }} onClick={() => handleWeatherSearch()} />
                        </div>
                    </div>

                    {isLoadingWeather ? (
                        <div className="loading-state"><Loader2 className="spin" /></div>
                    ) : weather && (
                        <>
                            <div className="weather-main">
                                <div className="weather-icon-large">
                                    {renderWeatherIcon(weather.icon)}
                                </div>
                                <div>
                                    <div className="temperature-display">{weather.temperature}°</div>
                                    <div className="weather-desc">{weather.condition}</div>
                                </div>
                            </div>

                            <div className="weather-details">
                                <div className="weather-metric">
                                    <Wind size={20} />
                                    <span>{weather.wind_speed} km/h</span>
                                </div>
                                <div className="weather-metric">
                                    <Droplets size={20} />
                                    <span>{weather.humidity}%</span>
                                </div>
                            </div>
                        </>
                    )}
                </div>

                {/* Currency Converter */}
                <div className="currency-converter premium-card">
                    <div className="currency-header">
                        <h3>Currency</h3>
                        <RefreshCw size={18} className="text-gray-400" />
                    </div>

                    <div className="converter-form">
                        <div className="input-group">
                            <input
                                type="number"
                                value={amount}
                                onChange={(e) => setAmount(e.target.value)}
                                className="input-premium"
                            />
                        </div>
                        <div className="currency-row" style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
                            <select value={fromCurrency} onChange={e => setFromCurrency(e.target.value)} className="input-premium">
                                <option value="USD">USD</option>
                                <option value="EUR">EUR</option>
                                <option value="GBP">GBP</option>
                                <option value="JPY">JPY</option>
                            </select>
                            <ArrowRight size={20} />
                            <select value={toCurrency} onChange={e => setToCurrency(e.target.value)} className="input-premium">
                                <option value="EUR">EUR</option>
                                <option value="USD">USD</option>
                                <option value="GBP">GBP</option>
                                <option value="JPY">JPY</option>
                            </select>
                        </div>
                        <button onClick={handleConvert} className="btn-premium" disabled={isLoadingConversion}>
                            {isLoadingConversion ? <Loader2 className="spin" size={18} /> : 'Convert'}
                        </button>

                        {conversionResult && (
                            <div className="conversion-result" style={{ marginTop: '16px', textAlign: 'center', fontSize: '1.5rem', fontWeight: 'bold' }}>
                                <span className="result-amount">{conversionResult.toFixed(2)}</span>
                                <span className="result-currency" style={{ marginLeft: '4px', fontSize: '1rem', color: 'gray' }}>{toCurrency}</span>
                            </div>
                        )}
                    </div>
                </div>

                {/* Flight Tracker */}
                <div className="flight-tracker premium-card">
                    <div className="currency-header">
                        <h3>Flight Status</h3>
                        <Plane size={18} className="text-gray-400" />
                    </div>

                    <div className="flight-form">
                        <div className="input-group">
                            <input
                                type="text"
                                value={flightNumber}
                                onChange={(e) => setFlightNumber(e.target.value)}
                                placeholder="e.g. AA123"
                                className="input-premium"
                            />
                        </div>
                        <button onClick={handleFlightSearch} className="btn-premium" disabled={isLoadingFlight}>
                            {isLoadingFlight ? <Loader2 className="spin" size={18} /> : 'Track Flight'}
                        </button>
                    </div>

                    {flightStatus && (
                        <div className="flight-result" style={{ marginTop: '16px', padding: '12px', background: '#f8fafc', borderRadius: '12px' }}>
                            <div className="flight-route" style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: '600', justifyContent: 'space-between' }}>
                                <div>
                                    <div className="airport-code">DEP: {flightStatus.departure}</div>
                                </div>
                                <ArrowRight size={14} />
                                <div>
                                    <div className="airport-code">ARR: {flightStatus.arrival}</div>
                                </div>
                            </div>
                            <div className="flight-meta" style={{ marginTop: 8, fontSize: '0.9rem', color: 'gray' }}>
                                Gate {flightStatus.gate} • Terminal {flightStatus.terminal}
                            </div>
                            <div className={`status-badge`} style={{ marginTop: '8px', background: flightStatus.status === 'Delayed' ? '#fecaca' : '#dcfce7', color: flightStatus.status === 'Delayed' ? 'red' : '#166534', padding: '4px 8px', borderRadius: '100px', fontSize: '0.8rem', display: 'inline-block' }}>
                                {flightStatus.status}
                            </div>
                        </div>
                    )}
                </div>

                {/* News Feed */}
                <div className="news-feed premium-card">
                    <div className="currency-header">
                        <h3>Travel Intelligence</h3>
                        <TrendingUp size={18} className="text-gray-400" />
                    </div>

                    <div className="news-list">
                        {news.map((item, i) => (
                            <div key={i} className="news-item">
                                {item.urlToImage && (
                                    <img src={item.urlToImage} alt="" className="news-image" />
                                )}
                                <div className="news-title">{item.title}</div>
                                <div className="news-meta" style={{ display: 'flex', gap: '8px', fontSize: '0.8rem', color: 'gray' }}>
                                    <span>{new Date(item.publishedAt).toLocaleDateString()}</span>
                                    <span>•</span>
                                    <span>{item.source.name}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
}
