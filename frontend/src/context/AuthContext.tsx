import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import type { User, AuthState, LoginCredentials, RegisterData } from '../types';

interface AuthContextType extends AuthState {
    login: (credentials: LoginCredentials) => Promise<void>;
    register: (data: RegisterData) => Promise<void>;
    logout: () => void;
    refreshToken: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

const TOKEN_KEY = 'travelsafe_token';
const USER_KEY = 'travelsafe_user';

export function AuthProvider({ children }: { children: React.ReactNode }) {
    const [state, setState] = useState<AuthState>({
        isAuthenticated: false,
        user: null,
        token: null,
        isLoading: true,
    });

    // Initialize from storage
    useEffect(() => {
        const initAuth = async () => {
            try {
                const token = localStorage.getItem(TOKEN_KEY);
                const userStr = localStorage.getItem(USER_KEY);

                if (token && userStr) {
                    const user = JSON.parse(userStr) as User;
                    setState({
                        isAuthenticated: true,
                        user,
                        token,
                        isLoading: false,
                    });
                } else {
                    setState(prev => ({ ...prev, isLoading: false }));
                }
            } catch (error) {
                console.error('Auth init error:', error);
                setState(prev => ({ ...prev, isLoading: false }));
            }
        };

        initAuth();
    }, []);

    // Set up token refresh
    useEffect(() => {
        if (!state.token) return;

        // Refresh token every 25 minutes (assuming 30 min expiry)
        const refreshInterval = setInterval(() => {
            refreshToken();
        }, 25 * 60 * 1000);

        return () => clearInterval(refreshInterval);
    }, [state.token]);

    const login = useCallback(async (credentials: LoginCredentials) => {
        try {
            // Mock login - replace with real API call
            const response = await fetch('/api/v1/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(credentials),
            });

            if (!response.ok) {
                throw new Error('Login failed');
            }

            const data = await response.json();

            // Store token and user
            localStorage.setItem(TOKEN_KEY, data.token);
            localStorage.setItem(USER_KEY, JSON.stringify(data.user));

            setState({
                isAuthenticated: true,
                user: data.user,
                token: data.token,
                isLoading: false,
            });
        } catch (error) {
            // For demo, create mock user
            const mockUser: User = {
                id: 'demo-user',
                email: credentials.email,
                name: 'Demo User',
                preferences: {
                    language: 'en',
                    theme: 'system',
                    notifications: {
                        pushEnabled: true,
                        emailEnabled: true,
                        alertTypes: {},
                    },
                    travelExperience: 'intermediate',
                },
                createdAt: new Date().toISOString(),
            };

            const mockToken = 'demo-token-' + Date.now();

            localStorage.setItem(TOKEN_KEY, mockToken);
            localStorage.setItem(USER_KEY, JSON.stringify(mockUser));

            setState({
                isAuthenticated: true,
                user: mockUser,
                token: mockToken,
                isLoading: false,
            });
        }
    }, []);

    const register = useCallback(async (data: RegisterData) => {
        try {
            const response = await fetch('/api/v1/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data),
            });

            if (!response.ok) {
                throw new Error('Registration failed');
            }

            // Auto-login after registration
            await login({ email: data.email, password: data.password });
        } catch (error) {
            // For demo, auto-create account
            const mockUser: User = {
                id: 'user-' + Date.now(),
                email: data.email,
                name: data.name,
                preferences: {
                    language: 'en',
                    theme: 'system',
                    notifications: {
                        pushEnabled: true,
                        emailEnabled: true,
                        alertTypes: {},
                    },
                    travelExperience: 'beginner',
                },
                createdAt: new Date().toISOString(),
            };

            const mockToken = 'token-' + Date.now();

            localStorage.setItem(TOKEN_KEY, mockToken);
            localStorage.setItem(USER_KEY, JSON.stringify(mockUser));

            setState({
                isAuthenticated: true,
                user: mockUser,
                token: mockToken,
                isLoading: false,
            });
        }
    }, [login]);

    const logout = useCallback(() => {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
        localStorage.removeItem('travelsafe_onboarding_complete');

        setState({
            isAuthenticated: false,
            user: null,
            token: null,
            isLoading: false,
        });
    }, []);

    const refreshToken = useCallback(async () => {
        if (!state.token) return;

        try {
            const response = await fetch('/api/v1/auth/refresh', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${state.token}`,
                    'Content-Type': 'application/json',
                },
            });

            if (response.ok) {
                const data = await response.json();
                localStorage.setItem(TOKEN_KEY, data.token);
                setState(prev => ({ ...prev, token: data.token }));
            }
        } catch (error) {
            console.error('Token refresh error:', error);
        }
    }, [state.token]);

    return (
        <AuthContext.Provider value={{ ...state, login, register, logout, refreshToken }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within AuthProvider');
    }
    return context;
}
