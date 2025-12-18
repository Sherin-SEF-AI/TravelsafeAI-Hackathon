import { useNavigate } from 'react-router-dom';
import {
    Shield, MapPin, Phone, Globe, Plane, AlertTriangle,
    Eye, Gamepad2, Volume2, Cloud, MessageCircle
} from 'lucide-react';
import './FeaturesHub.css';

interface FeatureCard {
    title: string;
    description: string;
    icon: React.ReactNode;
    path: string;
    color: string;
    badge?: string;
}

const features: { category: string; items: FeatureCard[] }[] = [
    {
        category: "🚨 Emergency & Safety",
        items: [
            { title: "Emergency Mode", description: "SOS, call police, share location", icon: <Phone size={28} />, path: "/emergency", color: "#dc2626" },
            { title: "Voice Hotline", description: "Speak emergency phrases in local language", icon: <Volume2 size={28} />, path: "/emergency/hotline", color: "#ef4444", badge: "NEW" },
            { title: "Scam Database", description: "Crowdsourced scam reports + AI analysis", icon: <Eye size={28} />, path: "/safety/scams", color: "#7c3aed", badge: "NEW" },
            { title: "Geofence Alerts", description: "Auto-notify in danger zones", icon: <MapPin size={28} />, path: "/safety/geofence", color: "#22c55e", badge: "NEW" },
        ]
    },
    {
        category: "🤖 AI Features",
        items: [
            { title: "Safety Chat", description: "AI-powered travel safety assistant", icon: <MessageCircle size={28} />, path: "/ai/chat", color: "#0ea5e9" },
            { title: "Vision Sentinel", description: "Analyze images for safety risks", icon: <Eye size={28} />, path: "/ai/vision", color: "#8b5cf6" },
            { title: "Guardian AI", description: "Autonomous threat monitoring", icon: <Shield size={28} />, path: "/ai/guardian", color: "#10b981" },
            { title: "Crisis Simulator", description: "Interactive safety training", icon: <Gamepad2 size={28} />, path: "/ai/simulator", color: "#f59e0b" },
        ]
    },
    {
        category: "🌍 Travel Tools",
        items: [
            { title: "Travel Dashboard", description: "Weather, currency, flights", icon: <Cloud size={28} />, path: "/dashboard", color: "#06b6d4" },
            { title: "Visa Checker", description: "Check visa requirements", icon: <Globe size={28} />, path: "/visa", color: "#3b82f6" },
            { title: "Embassy Finder", description: "Locate nearest embassy", icon: <MapPin size={28} />, path: "/visa/embassies", color: "#6366f1" },
            { title: "Translation Helper", description: "Translate documents & phrases", icon: <Globe size={28} />, path: "/visa/translate", color: "#ec4899" },
        ]
    },
    {
        category: "📱 Planning",
        items: [
            { title: "Trip Planner", description: "Plan your safe journey", icon: <Plane size={28} />, path: "/trips", color: "#14b8a6" },
            { title: "Cultural Guide", description: "Local customs & etiquette", icon: <Globe size={28} />, path: "/guide", color: "#a855f7" },
            { title: "Safety Alerts", description: "Real-time travel warnings", icon: <AlertTriangle size={28} />, path: "/alerts", color: "#f97316" },
        ]
    }
];

export function FeaturesHub() {
    const navigate = useNavigate();

    return (
        <div className="features-hub">
            <header className="hub-header">
                <h1>🛡️ TravelSafe AI</h1>
                <p>All Features</p>
            </header>

            {features.map((section, idx) => (
                <div key={idx} className="feature-section">
                    <h2 className="section-title">{section.category}</h2>
                    <div className="features-grid">
                        {section.items.map((feature, i) => (
                            <button
                                key={i}
                                className="feature-card"
                                onClick={() => navigate(feature.path)}
                                style={{ '--accent': feature.color } as React.CSSProperties}
                            >
                                <div className="feature-icon" style={{ background: feature.color }}>
                                    {feature.icon}
                                </div>
                                <div className="feature-info">
                                    <h3>
                                        {feature.title}
                                        {feature.badge && <span className="feature-badge">{feature.badge}</span>}
                                    </h3>
                                    <p>{feature.description}</p>
                                </div>
                            </button>
                        ))}
                    </div>
                </div>
            ))}
        </div>
    );
}
