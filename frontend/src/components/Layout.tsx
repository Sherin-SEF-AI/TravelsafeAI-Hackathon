import { Outlet, NavLink } from 'react-router-dom'
import {
    Map,
    Plane,
    Shield,
    BookOpen,
    AlertTriangle,
    MessageCircle,
    Menu,
    X
} from 'lucide-react'
import { useState } from 'react'
import './Layout.css'

export default function Layout() {
    const [menuOpen, setMenuOpen] = useState(false)

    const navItems = [
        { to: '/', icon: Map, label: 'Dashboard' },
        { to: '/trips', icon: Plane, label: 'Trip Planner' },
        { to: '/cultural', icon: BookOpen, label: 'Cultural Guide' },
        { to: '/emergency', icon: AlertTriangle, label: 'Emergency' },
    ]

    return (
        <div className="layout">
            {/* Header */}
            <header className="header">
                <div className="header-content">
                    <div className="logo">
                        <Shield className="logo-icon" />
                        <span className="logo-text">TravelSafe AI</span>
                    </div>

                    <nav className={`nav ${menuOpen ? 'nav-open' : ''}`}>
                        {navItems.map(({ to, icon: Icon, label }) => (
                            <NavLink
                                key={to}
                                to={to}
                                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                                onClick={() => setMenuOpen(false)}
                            >
                                <Icon size={18} />
                                <span>{label}</span>
                            </NavLink>
                        ))}
                    </nav>

                    <div className="header-actions">
                        <button className="chat-toggle btn btn-primary">
                            <MessageCircle size={18} />
                            <span>AI Chat</span>
                        </button>

                        <button
                            className="menu-toggle"
                            onClick={() => setMenuOpen(!menuOpen)}
                        >
                            {menuOpen ? <X size={24} /> : <Menu size={24} />}
                        </button>
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="main-content">
                <Outlet />
            </main>

            {/* Mobile Nav Overlay */}
            {menuOpen && (
                <div
                    className="nav-overlay"
                    onClick={() => setMenuOpen(false)}
                />
            )}
        </div>
    )
}
