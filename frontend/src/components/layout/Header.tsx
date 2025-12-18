import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Bell, WifiOff, CloudOff, MapPin, MessageCircle } from 'lucide-react';
import { useOffline } from '../../context/OfflineContext';
import { useLocation } from '../../context/LocationContext';
import { GlobalSearch } from './GlobalSearch';
import './Header.css';

interface HeaderProps {
    title: string;
}

export function Header({ title }: HeaderProps) {
    const navigate = useNavigate();
    const { status: connectionStatus } = useOffline();
    const { permissionStatus } = useLocation();
    const [showSearch, setShowSearch] = useState(false);
    const [unreadCount] = useState(3); // Would come from alerts context

    const renderConnectionStatus = () => {
        switch (connectionStatus) {
            case 'offline':
                return (
                    <div className="status-indicator offline">
                        <WifiOff size={16} />
                    </div>
                );
            case 'syncing':
                return (
                    <div className="status-indicator syncing">
                        <CloudOff size={16} />
                    </div>
                );
            default:
                return null;
        }
    };

    return (
        <>
            <header className="app-header">
                <div className="header-left">
                    {permissionStatus === 'denied' && (
                        <button className="location-prompt" title="Enable location">
                            <MapPin size={18} />
                        </button>
                    )}
                </div>

                <h1 className="header-title">{title}</h1>

                <div className="header-right">
                    {renderConnectionStatus()}

                    <button
                        className="header-button chat-button"
                        onClick={() => navigate('/ai/chat')}
                        title="AI Safety Assistant"
                    >
                        <MessageCircle size={20} />
                    </button>

                    <button className="header-button" onClick={() => setShowSearch(true)}>
                        <Search size={20} />
                    </button>

                    <button className="header-button notification-button">
                        <Bell size={20} />
                        {unreadCount > 0 && (
                            <span className="notification-badge">{unreadCount > 9 ? '9+' : unreadCount}</span>
                        )}
                    </button>
                </div>
            </header>

            {showSearch && <GlobalSearch onClose={() => setShowSearch(false)} />}
        </>
    );
}

