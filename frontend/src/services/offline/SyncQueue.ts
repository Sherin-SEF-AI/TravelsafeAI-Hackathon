/**
 * Sync Queue Service for offline actions.
 * Queues actions performed offline and syncs them when connectivity returns.
 */

import { offlineStorage, type SyncQueueItem } from './OfflineStorage';

type SyncHandler = (item: SyncQueueItem) => Promise<boolean>;

class SyncQueue {
    private handlers: Map<string, SyncHandler> = new Map();
    private isSyncing: boolean = false;
    private syncInterval: ReturnType<typeof setInterval> | null = null;

    constructor() {
        // Register default handlers
        this.registerHandler('checkin', this.handleCheckinSync.bind(this));
        this.registerHandler('incident_report', this.handleIncidentSync.bind(this));
        this.registerHandler('feedback', this.handleFeedbackSync.bind(this));
        this.registerHandler('location_update', this.handleLocationSync.bind(this));
    }

    /**
     * Register a sync handler for a specific item type.
     */
    registerHandler(type: string, handler: SyncHandler): void {
        this.handlers.set(type, handler);
    }

    /**
     * Add an item to the sync queue.
     */
    async enqueue(type: SyncQueueItem['type'], data: unknown): Promise<string> {
        const id = await offlineStorage.addToSyncQueue({ type, data });

        // Try to sync immediately if online
        if (navigator.onLine) {
            this.processQueue();
        }

        return id;
    }

    /**
     * Get the number of pending items.
     */
    async getPendingCount(): Promise<number> {
        return offlineStorage.getSyncQueueCount();
    }

    /**
     * Get all pending items.
     */
    async getPendingItems(): Promise<SyncQueueItem[]> {
        return offlineStorage.getPendingSyncItems();
    }

    /**
     * Start automatic background sync.
     */
    startAutoSync(intervalMs: number = 30000): void {
        if (this.syncInterval) return;

        // Listen for online events
        window.addEventListener('online', this.onOnline.bind(this));

        // Start periodic sync
        this.syncInterval = setInterval(() => {
            if (navigator.onLine) {
                this.processQueue();
            }
        }, intervalMs);
    }

    /**
     * Stop automatic background sync.
     */
    stopAutoSync(): void {
        if (this.syncInterval) {
            clearInterval(this.syncInterval);
            this.syncInterval = null;
        }
        window.removeEventListener('online', this.onOnline.bind(this));
    }

    /**
     * Manually trigger sync processing.
     */
    async processQueue(): Promise<{ synced: number; failed: number }> {
        if (this.isSyncing || !navigator.onLine) {
            return { synced: 0, failed: 0 };
        }

        this.isSyncing = true;
        let synced = 0;
        let failed = 0;

        try {
            const items = await offlineStorage.getPendingSyncItems();

            for (const item of items) {
                const handler = this.handlers.get(item.type);
                if (!handler) {
                    console.warn(`No handler for sync item type: ${item.type}`);
                    continue;
                }

                await offlineStorage.updateSyncItemStatus(item.id, 'syncing');

                try {
                    const success = await handler(item);

                    if (success) {
                        await offlineStorage.removeSyncItem(item.id);
                        synced++;
                    } else {
                        await offlineStorage.updateSyncItemStatus(item.id, 'failed');
                        failed++;
                    }
                } catch (error) {
                    console.error(`Failed to sync item ${item.id}:`, error);
                    await offlineStorage.updateSyncItemStatus(item.id, 'failed');
                    failed++;
                }
            }
        } finally {
            this.isSyncing = false;
        }

        return { synced, failed };
    }

    private onOnline(): void {
        console.log('Connection restored, processing sync queue...');
        this.processQueue();
    }

    // Default sync handlers

    private async handleCheckinSync(item: SyncQueueItem): Promise<boolean> {
        try {
            const response = await fetch('/api/v1/emergency/checkin/record?user_id=demo-user', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(item.data),
            });
            return response.ok;
        } catch {
            return false;
        }
    }

    private async handleIncidentSync(item: SyncQueueItem): Promise<boolean> {
        try {
            const response = await fetch('/api/v1/safety/incidents/report', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(item.data),
            });
            return response.ok;
        } catch {
            return false;
        }
    }

    private async handleFeedbackSync(item: SyncQueueItem): Promise<boolean> {
        try {
            const response = await fetch('/api/v1/feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(item.data),
            });
            return response.ok;
        } catch {
            return false;
        }
    }

    private async handleLocationSync(item: SyncQueueItem): Promise<boolean> {
        try {
            const data = item.data as { share_id: string; latitude: number; longitude: number };
            const response = await fetch(`/api/v1/emergency/share/${data.share_id}/location`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data),
            });
            return response.ok;
        } catch {
            return false;
        }
    }
}

// Export singleton instance
export const syncQueue = new SyncQueue();
