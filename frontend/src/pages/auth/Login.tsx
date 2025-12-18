import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';
import { Eye, EyeOff, Mail, Lock, AlertCircle, Loader2, ArrowRight } from 'lucide-react';
import './Auth.css';

interface LoginProps {
    onSwitchToRegister: () => void;
    onForgotPassword: () => void;
}

export function Login({ onSwitchToRegister, onForgotPassword }: LoginProps) {
    const { t } = useTranslation();
    const { login } = useAuth();

    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState('');
    const [isLoading, setIsLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');

        if (!email || !password) {
            setError('Please fill in all fields');
            return;
        }

        setIsLoading(true);

        try {
            await login({ email, password });
        } catch (err) {
            setError(t('auth.loginError'));
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="auth-container">
            {/* Left Side - Hero Image */}
            <div className="auth-hero">
                <div className="hero-content">
                    <div className="hero-badge">
                        <span>New</span>
                        <p>AI Travel Assistant 2.0</p>
                    </div>
                    <h1>Explore the world with confidence and safety.</h1>
                    <p>Real-time risk assessment, visa requirements, and travel alerts powered by advanced AI.</p>
                </div>
                <div className="hero-overlay" />
            </div>

            {/* Right Side - Form */}
            <div className="auth-content">
                <div className="auth-card">
                    <div className="auth-header">
                        <div className="auth-logo">
                            <span className="logo-icon">🛡️</span>
                            <span className="logo-text">TravelSafe AI</span>
                        </div>
                        <h2>{t('auth.welcomeBack')}</h2>
                        <p className="auth-subtitle">{t('auth.loginSubtitle')}</p>
                    </div>

                    <form onSubmit={handleSubmit} className="auth-form">
                        {error && (
                            <div className="auth-error">
                                <AlertCircle size={16} />
                                <span>{error}</span>
                            </div>
                        )}

                        <div className="form-group">
                            <label htmlFor="email">{t('auth.email')}</label>
                            <div className="input-wrapper">
                                <Mail size={18} className="input-icon" />
                                <input
                                    id="email"
                                    type="email"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    placeholder="name@example.com"
                                    disabled={isLoading}
                                />
                            </div>
                        </div>

                        <div className="form-group">
                            <div className="label-row">
                                <label htmlFor="password">{t('auth.password')}</label>
                                <button
                                    type="button"
                                    className="forgot-password"
                                    onClick={onForgotPassword}
                                >
                                    {t('auth.forgotPassword')}
                                </button>
                            </div>
                            <div className="input-wrapper">
                                <Lock size={18} className="input-icon" />
                                <input
                                    id="password"
                                    type={showPassword ? 'text' : 'password'}
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    placeholder="••••••••"
                                    disabled={isLoading}
                                />
                                <button
                                    type="button"
                                    className="password-toggle"
                                    onClick={() => setShowPassword(!showPassword)}
                                >
                                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                                </button>
                            </div>
                        </div>

                        <button type="submit" className="auth-button" disabled={isLoading}>
                            {isLoading ? (
                                <>
                                    <Loader2 className="spin" size={18} />
                                    <span>{t('common.loading')}</span>
                                </>
                            ) : (
                                <>
                                    <span>{t('auth.login')}</span>
                                    <ArrowRight size={18} />
                                </>
                            )}
                        </button>
                    </form>

                    <div className="auth-footer">
                        <p>{t('auth.noAccount')}</p>
                        <button type="button" onClick={onSwitchToRegister}>
                            {t('auth.register')}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
