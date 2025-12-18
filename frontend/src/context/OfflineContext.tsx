import React, { createContext, useContext, useState, useEffect } from 'react';
import type { ConnectionStatus } from '../types';

interface OfflineContextType {
    status: ConnectionStatus;
    isOnline: boolean;
    pendingSyncCount: number;
    lastSyncTime: Date | null;
}

const OfflineContext = createContext<OfflineContextType | null>(null);

export function OfflineProvider({ children }: { children: React.ReactNode }) {
    const [status, setStatus] = useState<ConnectionStatus>(
        navigator.onLine ? 'online' : 'offline'
    );
    const [pendingSyncCount, setPendingSyncCount] = useState(0);
    const [lastSyncTime, setLastSyncTime] = useState<Date | null>(null);

    useEffect(() => {
        const handleOnline = () => {
            setStatus('syncing');
            // Simulate sync
            setTimeout(() => {
                setStatus('online');
                setLastSyncTime(new Date());
                setPendingSyncCount(0);
            }, 1000);
        };

        const handleOffline = () => {
            setStatus('offline');
        };

        window.addEventListener('online', handleOnline);
        window.addEventListener('offline', handleOffline);

        return () => {
            window.removeEventListener('online', handleOnline);
            window.removeEventListener('offline', handleOffline);
        };
    }, []);

    // Register service worker
    useEffect(() => {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js').catch((error) => {
                console.log('Service worker registration failed:', error);
            });
        }
    }, []);

    return (
        <OfflineContext.Provider
            value={{
                status,
                isOnline: status !== 'offline',
                pendingSyncCount,
                lastSyncTime,
            }}
        >
            {children}
        </OfflineContext.Provider>
    );
}

export function useOffline() {
    const context = useContext(OfflineContext);
    if (!context) {
        throw new Error('useOffline must be used within OfflineProvider');
    }
    return context;
}
