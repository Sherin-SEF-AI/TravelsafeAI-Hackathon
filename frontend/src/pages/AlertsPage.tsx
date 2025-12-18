import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
    Bell,
    Shield,
    Cloud,
    Heart,
    Plane,
    MapPin,
    Clock,
    ChevronRight,
    Filter,
    Check,
    X,
    RefreshCw
} from 'lucide-react';
import './Alerts.css';

interface Alert {
    id: string;
    type: 'safety' | 'health' | 'weather' | 'travel' | 'general';
    severity: 'critical' | 'warning' | 'info';
    title: string;
    message: string;
    location?: string;
    timestamp: Date;
    read: boolean;
    actionUrl?: string;
}

const MOCK_ALERTS: Alert[] = [
    {
        id: '1',
        type: 'safety',
        severity: 'critical',
        title: 'Civil Unrest Alert',
        message: 'Protests reported near central business district. Avoid the area and stay indoors if nearby.',
        location: 'Paris, France',
        timestamp: new Date(Date.now() - 1000 * 60 * 30),
        read: false,
        actionUrl: '/emergency'
    },
    {
        id: '2',
        type: 'travel',
        severity: 'warning',
        title: 'Flight Delay Notice',
        message: 'Your upcoming flight AF1234 has been delayed by 2 hours due to weather conditions.',
        location: 'CDG Airport',
        timestamp: new Date(Date.now() - 1000 * 60 * 60 * 2),
        read: false
    },
    {
        id: '3',
        type: 'health',
        severity: 'warning',
        title: 'Health Advisory',
        message: 'Increased dengue fever cases reported. Use mosquito repellent and wear long sleeves.',
        location: 'Bangkok, Thailand',
        timestamp: new Date(Date.now() - 1000 * 60 * 60 * 5),
        read: true
    },
    {
        id: '4',
        type: 'weather',
        severity: 'info',
        title: 'Weather Update',
        message: 'Heavy rain expected this afternoon. Carry an umbrella and plan indoor activities.',
        location: 'Tokyo, Japan',
        timestamp: new Date(Date.now() - 1000 * 60 * 60 * 8),
        read: true
    },
    {
        id: '5',
        type: 'general',
        severity: 'info',
        title: 'Visa Reminder',
        message: 'Your visa expires in 14 days. Consider applying for an extension if needed.',
        timestamp: new Date(Date.now() - 1000 * 60 * 60 * 24),
        read: false,
        actionUrl: '/visa'
    }
];

const ALERT_ICONS: Record<string, React.ComponentType<{ size?: number }>> = {
    safety: Shield,
    health: Heart,
    weather: Cloud,
    travel: Plane,
    general: Bell
};

const SEVERITY_COLORS: Record<string, string> = {
    critical: '#ef4444',
    warning: '#f59e0b',
    info: '#3b82f6'
};

export default function AlertsPage() {
    const navigate = useNavigate();
    const [alerts, setAlerts] = useState<Alert[]>(MOCK_ALERTS);
    const [filter, setFilter] = useState<string>('all');
    const [showFilters, setShowFilters] = useState(false);
    const [isRefreshing, setIsRefreshing] = useState(false);

    const unreadCount = alerts.filter(a => !a.read).length;

    const filteredAlerts = alerts.filter(alert => {
        if (filter === 'all') return true;
        if (filter === 'unread') return !alert.read;
        return alert.type === filter;
    });

    const markAsRead = (id: string) => {
        setAlerts(prev => prev.map(a =>
            a.id === id ? { ...a, read: true } : a
        ));
    };

    const markAllAsRead = () => {
        setAlerts(prev => prev.map(a => ({ ...a, read: true })));
    };

    const dismissAlert = (id: string) => {
        setAlerts(prev => prev.filter(a => a.id !== id));
    };

    const refreshAlerts = async () => {
        setIsRefreshing(true);
        // Simulate API call
        await new Promise(resolve => setTimeout(resolve, 1000));
        setIsRefreshing(false);
    };

    const formatTime = (date: Date) => {
        const now = new Date();
        const diff = now.getTime() - date.getTime();
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);

        if (minutes < 60) return `${minutes}m ago`;
        if (hours < 24) return `${hours}h ago`;
        return `${days}d ago`;
    };

    const handleAlertClick = (alert: Alert) => {
        markAsRead(alert.id);
        if (alert.actionUrl) {
            navigate(alert.actionUrl);
        }
    };

    return (
        <div className="alerts-page">
            <div className="alerts-header">
                <div className="header-top">
                    <h1>
                        <Bell size={24} />
                        Alerts
                        {unreadCount > 0 && (
                            <span className="unread-badge">{unreadCount}</span>
                        )}
                    </h1>
                    <div className="header-actions">
                        <button
                            className={`icon-btn ${isRefreshing ? 'spinning' : ''}`}
                            onClick={refreshAlerts}
                            disabled={isRefreshing}
                        >
                            <RefreshCw size={20} />
                        </button>
                        <button
                            className={`icon-btn ${showFilters ? 'active' : ''}`}
                            onClick={() => setShowFilters(!showFilters)}
                        >
                            <Filter size={20} />
                        </button>
                    </div>
                </div>

                {showFilters && (
                    <div className="filter-bar">
                        {['all', 'unread', 'safety', 'health', 'weather', 'travel'].map(f => (
                            <button
                                key={f}
                                className={`filter-chip ${filter === f ? 'active' : ''}`}
                                onClick={() => setFilter(f)}
                            >
                                {f.charAt(0).toUpperCase() + f.slice(1)}
                            </button>
                        ))}
                    </div>
                )}

                {unreadCount > 0 && (
                    <button className="mark-all-btn" onClick={markAllAsRead}>
                        <Check size={16} />
                        Mark all as read
                    </button>
                )}
            </div>

            <div className="alerts-list">
                {filteredAlerts.length === 0 ? (
                    <div className="empty-state">
                        <Bell size={48} />
                        <h3>No Alerts</h3>
                        <p>You're all caught up! Check back later for updates.</p>
                    </div>
                ) : (
                    filteredAlerts.map(alert => {
                        const Icon = ALERT_ICONS[alert.type] || Bell;
                        return (
                            <div
                                key={alert.id}
                                className={`alert-card ${alert.severity} ${alert.read ? 'read' : 'unread'}`}
                                onClick={() => handleAlertClick(alert)}
                            >
                                <div
                                    className="alert-icon"
                                    style={{ backgroundColor: `${SEVERITY_COLORS[alert.severity]}15`, color: SEVERITY_COLORS[alert.severity] }}
                                >
                                    <Icon size={22} />
                                </div>

                                <div className="alert-content">
                                    <div className="alert-header">
                                        <h3>{alert.title}</h3>
                                        <span className={`severity-badge ${alert.severity}`}>
                                            {alert.severity}
                                        </span>
                                    </div>
                                    <p className="alert-message">{alert.message}</p>
                                    <div className="alert-meta">
                                        {alert.location && (
                                            <span className="location">
                                                <MapPin size={14} />
                                                {alert.location}
                                            </span>
                                        )}
                                        <span className="time">
                                            <Clock size={14} />
                                            {formatTime(alert.timestamp)}
                                        </span>
                                    </div>
                                </div>

                                <div className="alert-actions">
                                    {alert.actionUrl && (
                                        <ChevronRight size={20} className="action-arrow" />
                                    )}
                                    <button
                                        className="dismiss-btn"
                                        onClick={(e) => {
                                            e.stopPropagation();
                                            dismissAlert(alert.id);
                                        }}
                                    >
                                        <X size={18} />
                                    </button>
                                </div>

                                {!alert.read && <div className="unread-dot" />}
                            </div>
                        );
                    })
                )}
            </div>
        </div>
    );
}
