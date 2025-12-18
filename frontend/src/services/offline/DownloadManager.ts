/**
 * Download Manager for offline destination data.
 * Handles downloading, versioning, and cleanup of destination packages.
 */

import { offlineStorage, type DownloadedDestination } from './OfflineStorage';

interface DownloadProgress {
    destinationId: string;
    destinationName: string;
    status: 'pending' | 'downloading' | 'complete' | 'failed';
    progress: number; // 0-100
    currentStep: string;
    error?: string;
}

interface DestinationPackage {
    id: string;
    name: string;
    countryCode: string;
    version: number;
    safetyData: {
        zones: unknown[];
        scores: unknown[];
    };
    culturalGuide: unknown;
    emergencyData: {
        numbers: unknown;
        phrases: unknown[];
    };
    estimatedSizeBytes: number;
}

type ProgressCallback = (progress: DownloadProgress) => void;

class DownloadManager {
    private activeDownloads: Map<string, DownloadProgress> = new Map();
    private progressListeners: Map<string, ProgressCallback[]> = new Map();

    /**
     * Download a destination for offline use.
     */
    async downloadDestination(
        destinationId: string,
        destinationName: string,
        countryCode: string,
        onProgress?: ProgressCallback
    ): Promise<void> {
        // Register progress listener
        if (onProgress) {
            const listeners = this.progressListeners.get(destinationId) || [];
            listeners.push(onProgress);
            this.progressListeners.set(destinationId, listeners);
        }

        // Initialize progress
        const progress: DownloadProgress = {
            destinationId,
            destinationName,
            status: 'downloading',
            progress: 0,
            currentStep: 'Starting download...',
        };
        this.activeDownloads.set(destinationId, progress);
        this.notifyProgress(destinationId, progress);

        try {
            // Step 1: Fetch destination package (simulated)
            this.updateProgress(destinationId, 10, 'Fetching destination data...');
            const pkg = await this.fetchDestinationPackage(destinationId, countryCode);

            // Step 2: Cache safety data
            this.updateProgress(destinationId, 30, 'Caching safety information...');
            await this.cacheSafetyData(destinationId, pkg.safetyData);

            // Step 3: Cache cultural guide
            this.updateProgress(destinationId, 50, 'Caching cultural guide...');
            await offlineStorage.cacheCulturalGuide(destinationId, pkg.culturalGuide);

            // Step 4: Cache emergency data
            this.updateProgress(destinationId, 70, 'Caching emergency information...');
            await offlineStorage.cacheEmergencyData(countryCode, pkg.emergencyData.numbers);
            await offlineStorage.cachePhrases(countryCode, pkg.emergencyData.phrases);

            // Step 5: Save destination metadata
            this.updateProgress(destinationId, 90, 'Finalizing...');
            const destination: DownloadedDestination = {
                id: destinationId,
                name: destinationName,
                countryCode,
                downloadedAt: new Date().toISOString(),
                lastUpdated: new Date().toISOString(),
                version: pkg.version,
                sizeBytes: pkg.estimatedSizeBytes,
            };
            await offlineStorage.saveDestination(destination);

            // Complete
            this.updateProgress(destinationId, 100, 'Download complete!');
            progress.status = 'complete';
            this.notifyProgress(destinationId, progress);
        } catch (error) {
            progress.status = 'failed';
            progress.error = error instanceof Error ? error.message : 'Download failed';
            this.notifyProgress(destinationId, progress);
            throw error;
        } finally {
            this.activeDownloads.delete(destinationId);
            this.progressListeners.delete(destinationId);
        }
    }

    /**
     * Check if a destination has updates available.
     */
    async checkForUpdates(destinationId: string): Promise<boolean> {
        const local = await offlineStorage.getDestination(destinationId);
        if (!local) return false;

        try {
            // Fetch current version from server
            const response = await fetch(`/api/v1/offline/destinations/${destinationId}/version`);
            if (!response.ok) return false;

            const { version } = await response.json();
            return version > local.version;
        } catch {
            return false;
        }
    }

    /**
     * Delete a downloaded destination.
     */
    async deleteDestination(destinationId: string): Promise<void> {
        await offlineStorage.deleteDestination(destinationId);
    }

    /**
     * Get all downloaded destinations.
     */
    async getDownloadedDestinations(): Promise<DownloadedDestination[]> {
        return offlineStorage.getAllDestinations();
    }

    /**
     * Get active download progress.
     */
    getActiveDownloads(): DownloadProgress[] {
        return Array.from(this.activeDownloads.values());
    }

    /**
     * Clean up old downloads to free storage.
     */
    async cleanupOldDownloads(maxAgeDays: number = 30): Promise<number> {
        const destinations = await offlineStorage.getAllDestinations();
        const cutoff = new Date();
        cutoff.setDate(cutoff.getDate() - maxAgeDays);

        let cleaned = 0;
        for (const dest of destinations) {
            const downloadedAt = new Date(dest.downloadedAt);
            if (downloadedAt < cutoff) {
                await offlineStorage.deleteDestination(dest.id);
                cleaned++;
            }
        }

        return cleaned;
    }

    private async fetchDestinationPackage(
        destinationId: string,
        countryCode: string
    ): Promise<DestinationPackage> {
        // In production, this would fetch from the API
        // For now, return mock data
        await new Promise(resolve => setTimeout(resolve, 500)); // Simulate network

        return {
            id: destinationId,
            name: destinationId,
            countryCode,
            version: 1,
            safetyData: {
                zones: [],
                scores: [],
            },
            culturalGuide: {
                greetings: [],
                customs: [],
                taboos: [],
                tips: [],
            },
            emergencyData: {
                numbers: { police: '112', ambulance: '112', fire: '112' },
                phrases: [
                    { key: 'help', english: 'Help!', local: 'Au secours!', phonetic: 'oh suh-KOOR' },
                ],
            },
            estimatedSizeBytes: 50000,
        };
    }

    private async cacheSafetyData(_destinationId: string, _safetyData: unknown): Promise<void> {
        // Cache safety zones and scores
        // This would be more sophisticated in production
        await new Promise(resolve => setTimeout(resolve, 200));
    }

    private updateProgress(destinationId: string, progress: number, step: string): void {
        const current = this.activeDownloads.get(destinationId);
        if (current) {
            current.progress = progress;
            current.currentStep = step;
            this.notifyProgress(destinationId, current);
        }
    }

    private notifyProgress(destinationId: string, progress: DownloadProgress): void {
        const listeners = this.progressListeners.get(destinationId) || [];
        listeners.forEach(cb => cb(progress));
    }
}

// Export singleton instance
export const downloadManager = new DownloadManager();
export type { DownloadProgress, DestinationPackage };
