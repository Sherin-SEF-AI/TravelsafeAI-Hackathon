import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Download, Trash2, HardDrive, Cloud, RefreshCw, Wifi, WifiOff, Database } from 'lucide-react';
import { offlineStorage, downloadManager, syncQueue, type DownloadedDestination } from '../../services/offline';
import './Settings.css';

export function OfflineDataPage() {
    const navigate = useNavigate();
    const [destinations, setDestinations] = useState<DownloadedDestination[]>([]);
    const [storageStats, setStorageStats] = useState<{
        destinations: number;
        safetyData: number;
        culturalGuides: number;
        syncQueue: number;
        estimatedSizeBytes: number;
    } | null>(null);
    const [isOnline, setIsOnline] = useState(navigator.onLine);
    const [syncPending, setSyncPending] = useState(0);
    const [isDownloading, setIsDownloading] = useState(false);

    useEffect(() => {
        loadData();

        // Listen for online/offline events
        const handleOnline = () => setIsOnline(true);
        const handleOffline = () => setIsOnline(false);

        window.addEventListener('online', handleOnline);
        window.addEventListener('offline', handleOffline);

        return () => {
            window.removeEventListener('online', handleOnline);
            window.removeEventListener('offline', handleOffline);
        };
    }, []);

    const loadData = async () => {
        const [dests, stats, pending] = await Promise.all([
            downloadManager.getDownloadedDestinations(),
            offlineStorage.getStorageStats(),
            syncQueue.getPendingCount(),
        ]);

        setDestinations(dests);
        setStorageStats(stats);
        setSyncPending(pending);
    };

    const handleDownloadDestination = async (id: string, name: string, countryCode: string) => {
        setIsDownloading(true);
        try {
            await downloadManager.downloadDestination(id, name, countryCode, (progress) => {
                console.log(`Download progress: ${progress.progress}% - ${progress.currentStep}`);
            });
            await loadData();
        } catch (error) {
            console.error('Download failed:', error);
        } finally {
            setIsDownloading(false);
        }
    };

    const handleDeleteDestination = async (id: string) => {
        if (!confirm('Delete this downloaded destination? You will need to re-download to access it offline.')) {
            return;
        }

        await downloadManager.deleteDestination(id);
        await loadData();
    };

    const handleSyncNow = async () => {
        const result = await syncQueue.processQueue();
        console.log(`Synced ${result.synced} items, ${result.failed} failed`);
        await loadData();
    };

    const handleClearAll = async () => {
        if (!confirm('Clear all offline data? This cannot be undone.')) {
            return;
        }

        await offlineStorage.clearAll();
        await loadData();
    };

    const formatBytes = (bytes: number): string => {
        if (bytes < 1024) return `${bytes} B`;
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    };

    const formatDate = (dateString: string): string => {
        return new Date(dateString).toLocaleDateString(undefined, {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
        });
    };

    // Sample destinations that can be downloaded
    const availableDestinations = [
        { id: 'paris', name: 'Paris, France', countryCode: 'FR' },
        { id: 'tokyo', name: 'Tokyo, Japan', countryCode: 'JP' },
        { id: 'dubai', name: 'Dubai, UAE', countryCode: 'AE' },
        { id: 'bangkok', name: 'Bangkok, Thailand', countryCode: 'TH' },
        { id: 'rome', name: 'Rome, Italy', countryCode: 'IT' },
    ];

    const downloadedIds = new Set(destinations.map(d => d.id));
    const notDownloaded = availableDestinations.filter(d => !downloadedIds.has(d.id));

    return (
        <div className="settings-page offline-data-page">
            {/* Header */}
            <div className="page-header">
                <button className="back-button" onClick={() => navigate(-1)}>
                    <ArrowLeft size={24} />
                </button>
                <h1>Offline Data</h1>
            </div>

            {/* Connection Status */}
            <div className={`connection-status ${isOnline ? 'online' : 'offline'}`}>
                {isOnline ? <Wifi size={20} /> : <WifiOff size={20} />}
                <span>{isOnline ? 'Connected' : 'Offline'}</span>
                {syncPending > 0 && (
                    <span className="sync-badge">{syncPending} pending</span>
                )}
            </div>

            {/* Storage Stats */}
            {storageStats && (
                <div className="storage-stats-card">
                    <div className="stats-header">
                        <HardDrive size={20} />
                        <h2>Storage Used</h2>
                    </div>
                    <div className="stats-total">
                        {formatBytes(storageStats.estimatedSizeBytes)}
                    </div>
                    <div className="stats-breakdown">
                        <div className="stat-item">
                            <span>Destinations</span>
                            <span>{storageStats.destinations}</span>
                        </div>
                        <div className="stat-item">
                            <span>Safety Data</span>
                            <span>{storageStats.safetyData} entries</span>
                        </div>
                        <div className="stat-item">
                            <span>Cultural Guides</span>
                            <span>{storageStats.culturalGuides}</span>
                        </div>
                        {storageStats.syncQueue > 0 && (
                            <div className="stat-item pending">
                                <span>Pending Sync</span>
                                <span>{storageStats.syncQueue} items</span>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Sync Actions */}
            {syncPending > 0 && (
                <div className="sync-actions">
                    <button
                        className="sync-now-button"
                        onClick={handleSyncNow}
                        disabled={!isOnline}
                    >
                        <RefreshCw size={18} />
                        Sync Now ({syncPending} pending)
                    </button>
                </div>
            )}

            {/* Downloaded Destinations */}
            <div className="section">
                <h2>
                    <Database size={18} />
                    Downloaded Destinations
                </h2>

                {destinations.length === 0 ? (
                    <div className="empty-section">
                        <Cloud size={32} />
                        <p>No destinations downloaded yet</p>
                    </div>
                ) : (
                    <div className="destinations-list">
                        {destinations.map((dest) => (
                            <div key={dest.id} className="destination-card">
                                <div className="dest-info">
                                    <h3>{dest.name}</h3>
                                    <span className="dest-meta">
                                        Downloaded {formatDate(dest.downloadedAt)} • {formatBytes(dest.sizeBytes)}
                                    </span>
                                </div>
                                <button
                                    className="delete-btn"
                                    onClick={() => handleDeleteDestination(dest.id)}
                                >
                                    <Trash2 size={18} />
                                </button>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Available to Download */}
            {notDownloaded.length > 0 && (
                <div className="section">
                    <h2>
                        <Download size={18} />
                        Available to Download
                    </h2>
                    <div className="destinations-list">
                        {notDownloaded.map((dest) => (
                            <div key={dest.id} className="destination-card available">
                                <div className="dest-info">
                                    <h3>{dest.name}</h3>
                                    <span className="dest-meta">~50 KB</span>
                                </div>
                                <button
                                    className="download-btn"
                                    onClick={() => handleDownloadDestination(dest.id, dest.name, dest.countryCode)}
                                    disabled={isDownloading || !isOnline}
                                >
                                    <Download size={18} />
                                </button>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Clear All */}
            <div className="danger-zone">
                <button className="clear-all-button" onClick={handleClearAll}>
                    <Trash2 size={18} />
                    Clear All Offline Data
                </button>
            </div>
        </div>
    );
}
