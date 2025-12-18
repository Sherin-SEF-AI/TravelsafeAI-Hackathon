import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
    Mail,
    Phone,
    Globe,
    Shield,
    Bell,
    LogOut,
    ChevronRight,
    Edit3,
    MapPin,
    Languages,
    Moon,
    Wifi,
    HelpCircle,
    FileText,
    Heart
} from 'lucide-react';
import './Profile.css';

interface UserSettings {
    notifications: boolean;
    darkMode: boolean;
    offlineMode: boolean;
    language: string;
}

export default function ProfilePage() {
    const navigate = useNavigate();
    const { user, logout } = useAuth();
    const [settings, setSettings] = useState<UserSettings>({
        notifications: true,
        darkMode: false,
        offlineMode: false,
        language: 'en'
    });

    const menuItems = [
        {
            section: 'Safety',
            items: [
                { icon: Shield, label: 'Emergency Contacts', path: '/emergency/contacts', color: '#ef4444' },
                { icon: Heart, label: 'Medical Info', path: '/profile/medical', color: '#f43f5e' },
                { icon: FileText, label: 'Travel Documents', path: '/visa/documents', color: '#3b82f6' },
            ]
        },
        {
            section: 'Travel',
            items: [
                { icon: Globe, label: 'Visa Checker', path: '/visa', color: '#0d9488' },
                { icon: Languages, label: 'Translation Helper', path: '/visa/translate', color: '#f59e0b' },
                { icon: MapPin, label: 'Embassy Finder', path: '/visa/embassies', color: '#6366f1' },
            ]
        },
        {
            section: 'App Settings',
            items: [
                { icon: Bell, label: 'Notifications', toggle: 'notifications', color: '#8b5cf6' },
                { icon: Wifi, label: 'Offline Mode', path: '/settings/offline', color: '#06b6d4' },
                { icon: Moon, label: 'Dark Mode', toggle: 'darkMode', color: '#64748b' },
            ]
        },
        {
            section: 'Support',
            items: [
                { icon: HelpCircle, label: 'Help & FAQ', path: '/help', color: '#22c55e' },
                { icon: FileText, label: 'Privacy Policy', path: '/privacy', color: '#94a3b8' },
            ]
        }
    ];

    const handleToggle = (key: keyof UserSettings) => {
        setSettings(prev => ({ ...prev, [key]: !prev[key] }));
    };

    const handleLogout = () => {
        if (confirm('Are you sure you want to logout?')) {
            logout();
        }
    };

    return (
        <div className="profile-page">
            {/* Profile Header */}
            <div className="profile-header">
                <div className="profile-avatar">
                    <span className="avatar-text">
                        {user?.name?.charAt(0).toUpperCase() || 'U'}
                    </span>
                    <button className="edit-avatar-btn">
                        <Edit3 size={14} />
                    </button>
                </div>
                <div className="profile-info">
                    <h1>{user?.name || 'Traveler'}</h1>
                    <p className="email">
                        <Mail size={14} />
                        {user?.email || 'user@travelsafe.ai'}
                    </p>
                </div>
                <div className="profile-stats">
                    <div className="stat">
                        <span className="stat-value">12</span>
                        <span className="stat-label">Trips</span>
                    </div>
                    <div className="stat">
                        <span className="stat-value">8</span>
                        <span className="stat-label">Countries</span>
                    </div>
                    <div className="stat">
                        <span className="stat-value">Safe</span>
                        <span className="stat-label">Status</span>
                    </div>
                </div>
            </div>

            {/* Quick Info Card */}
            <div className="quick-info-card">
                <div className="info-row">
                    <Globe size={18} />
                    <span className="label">Home Country</span>
                    <span className="value">India 🇮🇳</span>
                </div>
                <div className="info-row">
                    <Phone size={18} />
                    <span className="label">Phone</span>
                    <span className="value">+91 98765 43210</span>
                </div>
                <div className="info-row">
                    <MapPin size={18} />
                    <span className="label">Current Location</span>
                    <span className="value">Paris, France</span>
                </div>
            </div>

            {/* Menu Sections */}
            {menuItems.map(section => (
                <div key={section.section} className="menu-section">
                    <h3 className="section-title">{section.section}</h3>
                    <div className="menu-list">
                        {section.items.map(item => (
                            <div
                                key={item.label}
                                className="menu-item"
                                onClick={() => {
                                    if (item.path) navigate(item.path);
                                    if (item.toggle) handleToggle(item.toggle as keyof UserSettings);
                                }}
                            >
                                <div
                                    className="menu-icon"
                                    style={{ backgroundColor: `${item.color}15`, color: item.color }}
                                >
                                    <item.icon size={20} />
                                </div>
                                <span className="menu-label">{item.label}</span>
                                {item.toggle ? (
                                    <div className={`toggle ${settings[item.toggle as keyof UserSettings] ? 'active' : ''}`}>
                                        <div className="toggle-knob" />
                                    </div>
                                ) : (
                                    <ChevronRight size={18} className="menu-arrow" />
                                )}
                            </div>
                        ))}
                    </div>
                </div>
            ))}

            {/* Logout Button */}
            <button className="logout-btn" onClick={handleLogout}>
                <LogOut size={20} />
                Sign Out
            </button>

            <p className="app-version">TravelSafe AI v2.0.0</p>
        </div>
    );
}
