import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '../context/AuthContext';
import { LocationProvider } from '../context/LocationContext';
import { ThemeProvider } from '../context/ThemeContext';
import { OfflineProvider } from '../context/OfflineContext';
import '../i18n/config';

// Configure React Query client
const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            staleTime: 5 * 60 * 1000, // 5 minutes
            gcTime: 30 * 60 * 1000, // 30 minutes (formerly cacheTime)
            retry: 2,
            retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
            refetchOnWindowFocus: false,
            refetchOnReconnect: true,
        },
        mutations: {
            retry: 1,
        },
    },
});

interface AppProvidersProps {
    children: React.ReactNode;
}

/**
 * Application provider hierarchy
 * Order matters - each provider can depend on those above it
 */
export function AppProviders({ children }: AppProvidersProps) {
    return (
        <QueryClientProvider client={queryClient}>
            <ThemeProvider>
                <OfflineProvider>
                    <AuthProvider>
                        <LocationProvider>
                            {children}
                        </LocationProvider>
                    </AuthProvider>
                </OfflineProvider>
            </ThemeProvider>
        </QueryClientProvider>
    );
}

export { queryClient };
