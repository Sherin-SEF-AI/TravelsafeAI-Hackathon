import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { Map, Plane, Bell, Grid, User, Shield } from 'lucide-react';
import './MainLayout.css';

const navItems = [
    { path: '/', icon: Map, label: 'Map', color: '#0d9488' },
    { path: '/trips', icon: Plane, label: 'Trips', color: '#3b82f6' },
    { path: '/features', icon: Grid, label: 'Features', color: '#8b5cf6' },
    { path: '/alerts', icon: Bell, label: 'Alerts', color: '#f59e0b', badge: 3 },
    { path: '/profile', icon: User, label: 'Profile', color: '#ec4899' },
];

export function MainLayout() {
    const location = useLocation();

    return (
        <div className="main-layout">
            {/* Premium Header */}
            <header className="app-header">
                <div className="header-content">
                    <div className="header-brand">
                        <Shield className="brand-icon" size={24} />
                        <span className="brand-name">TravelSafe</span>
                        <span className="brand-badge">AI</span>
                    </div>
                </div>
            </header>

            <main className="main-content">
                <Outlet />
            </main>

            {/* Premium Bottom Navigation */}
            <nav className="bottom-nav">
                <div className="nav-container">
                    {navItems.map(({ path, icon: Icon, label, color, badge }) => {
                        const isActive = location.pathname === path;
                        return (
                            <NavLink
                                key={path}
                                to={path}
                                className={`nav-item ${isActive ? 'active' : ''}`}
                            >
                                <div className="nav-icon-wrapper" style={{ '--accent-color': color } as React.CSSProperties}>
                                    <Icon size={22} />
                                    {badge && badge > 0 && (
                                        <span className="nav-badge">{badge}</span>
                                    )}
                                    {isActive && <div className="nav-indicator" />}
                                </div>
                                <span className="nav-label">{label}</span>
                            </NavLink>
                        );
                    })}
                </div>
            </nav>
        </div>
    );
}

