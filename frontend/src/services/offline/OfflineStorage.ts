/**
 * IndexedDB-based offline storage service using idb library.
 * Provides persistent storage for offline-first functionality.
 */

import { openDB, type IDBPDatabase } from 'idb';

const DB_NAME = 'travelsafe-offline';
const DB_VERSION = 1;

// Store names
const STORES = {
    DESTINATIONS: 'destinations',
    SAFETY_DATA: 'safety-data',
    CULTURAL_GUIDE: 'cultural-guide',
    EMERGENCY_DATA: 'emergency-data',
    PHRASES: 'phrases',
    MAP_TILES: 'map-tiles',
    SYNC_QUEUE: 'sync-queue',
    METADATA: 'metadata',
} as const;

interface DownloadedDestination {
    id: string;
    name: string;
    countryCode: string;
    downloadedAt: string;
    lastUpdated: string;
    version: number;
    sizeBytes: number;
}

interface SafetyDataCache {
    locationKey: string; // "lat,lng" rounded
    safetyScore: number;
    categories: Record<string, number>;
    riskFactors: string[];
    fetchedAt: string;
    expiresAt: string;
}

interface CulturalGuideCache {
    destinationId: string;
    content: unknown; // Cultural guide content
    fetchedAt: string;
}

interface SyncQueueItem {
    id: string;
    type: 'checkin' | 'incident_report' | 'feedback' | 'location_update';
    data: unknown;
    createdAt: string;
    retryCount: number;
    status: 'pending' | 'syncing' | 'failed';
}

class OfflineStorage {
    private db: IDBPDatabase | null = null;
    private initPromise: Promise<void> | null = null;

    /**
     * Initialize the database connection.
     */
    async init(): Promise<void> {
        if (this.db) return;
        if (this.initPromise) return this.initPromise;

        this.initPromise = this.createDatabase();
        await this.initPromise;
    }

    private async createDatabase(): Promise<void> {
        this.db = await openDB(DB_NAME, DB_VERSION, {
            upgrade(db) {
                // Destinations store
                if (!db.objectStoreNames.contains(STORES.DESTINATIONS)) {
                    db.createObjectStore(STORES.DESTINATIONS, { keyPath: 'id' });
                }

                // Safety data cache
                if (!db.objectStoreNames.contains(STORES.SAFETY_DATA)) {
                    const store = db.createObjectStore(STORES.SAFETY_DATA, { keyPath: 'locationKey' });
                    store.createIndex('expiresAt', 'expiresAt');
                }

                // Cultural guide cache
                if (!db.objectStoreNames.contains(STORES.CULTURAL_GUIDE)) {
                    db.createObjectStore(STORES.CULTURAL_GUIDE, { keyPath: 'destinationId' });
                }

                // Emergency data (numbers, phrases)
                if (!db.objectStoreNames.contains(STORES.EMERGENCY_DATA)) {
                    db.createObjectStore(STORES.EMERGENCY_DATA, { keyPath: 'countryCode' });
                }

                // Phrases for offline use
                if (!db.objectStoreNames.contains(STORES.PHRASES)) {
                    db.createObjectStore(STORES.PHRASES, { keyPath: 'countryCode' });
                }

                // Map tiles cache
                if (!db.objectStoreNames.contains(STORES.MAP_TILES)) {
                    const store = db.createObjectStore(STORES.MAP_TILES, { keyPath: 'tileKey' });
                    store.createIndex('destinationId', 'destinationId');
                }

                // Sync queue for offline actions
                if (!db.objectStoreNames.contains(STORES.SYNC_QUEUE)) {
                    const store = db.createObjectStore(STORES.SYNC_QUEUE, { keyPath: 'id' });
                    store.createIndex('status', 'status');
                    store.createIndex('createdAt', 'createdAt');
                }

                // Metadata store
                if (!db.objectStoreNames.contains(STORES.METADATA)) {
                    db.createObjectStore(STORES.METADATA, { keyPath: 'key' });
                }
            },
        });
    }

    private async getDb(): Promise<IDBPDatabase> {
        await this.init();
        if (!this.db) throw new Error('Database not initialized');
        return this.db;
    }

    // ============ Destinations ============

    async saveDestination(destination: DownloadedDestination): Promise<void> {
        const db = await this.getDb();
        await db.put(STORES.DESTINATIONS, destination);
    }

    async getDestination(id: string): Promise<DownloadedDestination | undefined> {
        const db = await this.getDb();
        return db.get(STORES.DESTINATIONS, id);
    }

    async getAllDestinations(): Promise<DownloadedDestination[]> {
        const db = await this.getDb();
        return db.getAll(STORES.DESTINATIONS);
    }

    async deleteDestination(id: string): Promise<void> {
        const db = await this.getDb();
        await db.delete(STORES.DESTINATIONS, id);
        // Also delete associated data
        await this.deleteDestinationData(id);
    }

    private async deleteDestinationData(destinationId: string): Promise<void> {
        const db = await this.getDb();

        // Delete cultural guide
        await db.delete(STORES.CULTURAL_GUIDE, destinationId);

        // Delete map tiles for this destination
        const tiles = await db.getAllFromIndex(STORES.MAP_TILES, 'destinationId', destinationId);
        const tx = db.transaction(STORES.MAP_TILES, 'readwrite');
        await Promise.all(tiles.map(tile => tx.store.delete(tile.tileKey)));
        await tx.done;
    }

    // ============ Safety Data Cache ============

    async cacheSafetyData(data: SafetyDataCache): Promise<void> {
        const db = await this.getDb();
        await db.put(STORES.SAFETY_DATA, data);
    }

    async getSafetyData(lat: number, lng: number): Promise<SafetyDataCache | undefined> {
        const db = await this.getDb();
        const key = `${Math.round(lat * 100)},${Math.round(lng * 100)}`;
        const data = await db.get(STORES.SAFETY_DATA, key);

        if (data && new Date(data.expiresAt) > new Date()) {
            return data;
        }
        return undefined;
    }

    async clearExpiredSafetyData(): Promise<number> {
        const db = await this.getDb();
        const now = new Date().toISOString();

        const all = await db.getAll(STORES.SAFETY_DATA);
        const expired = all.filter(item => item.expiresAt < now);

        const tx = db.transaction(STORES.SAFETY_DATA, 'readwrite');
        await Promise.all(expired.map(item => tx.store.delete(item.locationKey)));
        await tx.done;

        return expired.length;
    }

    // ============ Cultural Guide Cache ============

    async cacheCulturalGuide(destinationId: string, content: unknown): Promise<void> {
        const db = await this.getDb();
        await db.put(STORES.CULTURAL_GUIDE, {
            destinationId,
            content,
            fetchedAt: new Date().toISOString(),
        });
    }

    async getCulturalGuide(destinationId: string): Promise<CulturalGuideCache | undefined> {
        const db = await this.getDb();
        return db.get(STORES.CULTURAL_GUIDE, destinationId);
    }

    // ============ Emergency Data ============

    async cacheEmergencyData(countryCode: string, data: unknown): Promise<void> {
        const db = await this.getDb();
        await db.put(STORES.EMERGENCY_DATA, {
            countryCode,
            data,
            fetchedAt: new Date().toISOString(),
        });
    }

    async getEmergencyData(countryCode: string): Promise<unknown | undefined> {
        const db = await this.getDb();
        const result = await db.get(STORES.EMERGENCY_DATA, countryCode);
        return result?.data;
    }

    // ============ Phrases ============

    async cachePhrases(countryCode: string, phrases: unknown[]): Promise<void> {
        const db = await this.getDb();
        await db.put(STORES.PHRASES, {
            countryCode,
            phrases,
            fetchedAt: new Date().toISOString(),
        });
    }

    async getPhrases(countryCode: string): Promise<unknown[] | undefined> {
        const db = await this.getDb();
        const result = await db.get(STORES.PHRASES, countryCode);
        return result?.phrases;
    }

    // ============ Sync Queue ============

    async addToSyncQueue(item: Omit<SyncQueueItem, 'id' | 'createdAt' | 'retryCount' | 'status'>): Promise<string> {
        const db = await this.getDb();
        const id = `sync-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

        await db.add(STORES.SYNC_QUEUE, {
            ...item,
            id,
            createdAt: new Date().toISOString(),
            retryCount: 0,
            status: 'pending',
        });

        return id;
    }

    async getPendingSyncItems(): Promise<SyncQueueItem[]> {
        const db = await this.getDb();
        return db.getAllFromIndex(STORES.SYNC_QUEUE, 'status', 'pending');
    }

    async updateSyncItemStatus(id: string, status: SyncQueueItem['status']): Promise<void> {
        const db = await this.getDb();
        const item = await db.get(STORES.SYNC_QUEUE, id);
        if (item) {
            item.status = status;
            if (status === 'failed') {
                item.retryCount += 1;
            }
            await db.put(STORES.SYNC_QUEUE, item);
        }
    }

    async removeSyncItem(id: string): Promise<void> {
        const db = await this.getDb();
        await db.delete(STORES.SYNC_QUEUE, id);
    }

    async getSyncQueueCount(): Promise<number> {
        const db = await this.getDb();
        return db.count(STORES.SYNC_QUEUE);
    }

    // ============ Metadata ============

    async setMetadata(key: string, value: unknown): Promise<void> {
        const db = await this.getDb();
        await db.put(STORES.METADATA, { key, value, updatedAt: new Date().toISOString() });
    }

    async getMetadata<T>(key: string): Promise<T | undefined> {
        const db = await this.getDb();
        const result = await db.get(STORES.METADATA, key);
        return result?.value;
    }

    // ============ Storage Stats ============

    async getStorageStats(): Promise<{
        destinations: number;
        safetyData: number;
        culturalGuides: number;
        syncQueue: number;
        estimatedSizeBytes: number;
    }> {
        const db = await this.getDb();

        const [destinations, safetyData, culturalGuides, syncQueue] = await Promise.all([
            db.count(STORES.DESTINATIONS),
            db.count(STORES.SAFETY_DATA),
            db.count(STORES.CULTURAL_GUIDE),
            db.count(STORES.SYNC_QUEUE),
        ]);

        // Rough size estimation
        const estimatedSizeBytes =
            destinations * 50000 + // ~50KB per destination
            safetyData * 500 + // ~500B per safety entry
            culturalGuides * 100000; // ~100KB per guide

        return {
            destinations,
            safetyData,
            culturalGuides,
            syncQueue,
            estimatedSizeBytes,
        };
    }

    async clearAll(): Promise<void> {
        const db = await this.getDb();
        const stores = Object.values(STORES);

        for (const store of stores) {
            await db.clear(store);
        }
    }
}

// Export singleton instance
export const offlineStorage = new OfflineStorage();
export type { DownloadedDestination, SafetyDataCache, CulturalGuideCache, SyncQueueItem };
