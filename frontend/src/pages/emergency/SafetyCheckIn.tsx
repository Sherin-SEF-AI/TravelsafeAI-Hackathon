import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Clock, Check, AlertTriangle, Play, Pause, Settings } from 'lucide-react';
import './Emergency.css';

interface CheckInSchedule {
    id: string;
    interval_hours: number;
    is_active: boolean;
    next_due_at: string | null;
    last_check_in_at?: string;
}

export function SafetyCheckIn() {
    const navigate = useNavigate();
    const [schedule, setSchedule] = useState<CheckInSchedule | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [countdown, setCountdown] = useState<{ hours: number; minutes: number; seconds: number } | null>(null);
    const [showSettings, setShowSettings] = useState(false);
    const [intervalHours, setIntervalHours] = useState(24);

    useEffect(() => {
        fetchSchedule();
    }, []);

    // Countdown timer
    useEffect(() => {
        if (!schedule?.next_due_at) return;

        const updateCountdown = () => {
            const now = new Date();
            const due = new Date(schedule.next_due_at!);
            const diff = due.getTime() - now.getTime();

            if (diff <= 0) {
                setCountdown({ hours: 0, minutes: 0, seconds: 0 });
                return;
            }

            const hours = Math.floor(diff / (1000 * 60 * 60));
            const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
            const seconds = Math.floor((diff % (1000 * 60)) / 1000);

            setCountdown({ hours, minutes, seconds });
        };

        updateCountdown();
        const interval = setInterval(updateCountdown, 1000);

        return () => clearInterval(interval);
    }, [schedule?.next_due_at]);

    const fetchSchedule = async () => {
        setIsLoading(true);
        try {
            const res = await fetch('/api/v1/emergency/checkin/schedule?user_id=demo-user');
            if (res.ok) {
                const data = await res.json();
                setSchedule(data.schedule);
                if (data.schedule) {
                    setIntervalHours(data.schedule.interval_hours);
                }
            }
        } catch (e) {
            console.error('Failed to fetch schedule:', e);
        } finally {
            setIsLoading(false);
        }
    };

    const createSchedule = async () => {
        try {
            const res = await fetch('/api/v1/emergency/checkin/schedule?user_id=demo-user', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ interval_hours: intervalHours }),
            });

            if (res.ok) {
                await fetchSchedule();
                setShowSettings(false);
            }
        } catch (e) {
            console.error('Failed to create schedule:', e);
        }
    };

    const recordCheckIn = async () => {
        try {
            const res = await fetch('/api/v1/emergency/checkin/record?user_id=demo-user', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({}),
            });

            if (res.ok) {
                await fetchSchedule();
                // Show success feedback
                alert('Check-in recorded! Your contacts have been notified you are safe.');
            }
        } catch (e) {
            console.error('Failed to record check-in:', e);
        }
    };

    const togglePause = async () => {
        if (!schedule) return;

        const endpoint = schedule.is_active ? 'pause' : 'resume';
        try {
            await fetch(`/api/v1/emergency/checkin/${endpoint}?user_id=demo-user`, {
                method: 'POST',
            });
            await fetchSchedule();
        } catch (e) {
            console.error(`Failed to ${endpoint} schedule:`, e);
        }
    };

    const formatCountdown = () => {
        if (!countdown) return '--:--:--';
        return `${String(countdown.hours).padStart(2, '0')}:${String(countdown.minutes).padStart(2, '0')}:${String(countdown.seconds).padStart(2, '0')}`;
    };

    const isOverdue = countdown && countdown.hours === 0 && countdown.minutes === 0 && countdown.seconds === 0;

    return (
        <div className="checkin-page">
            {/* Header */}
            <div className="page-header">
                <button className="back-button" onClick={() => navigate('/emergency')}>
                    <ArrowLeft size={24} />
                </button>
                <h1>Safety Check-In</h1>
                <button className="settings-button" onClick={() => setShowSettings(true)}>
                    <Settings size={24} />
                </button>
            </div>

            {/* Info Banner */}
            <div className="info-banner">
                <Clock size={20} />
                <p>Regular check-ins let your emergency contacts know you're safe. If you miss a check-in, they'll be automatically notified.</p>
            </div>

            {isLoading ? (
                <div className="loading-state">Loading...</div>
            ) : !schedule ? (
                <div className="empty-state">
                    <Clock size={48} />
                    <h3>No Check-In Schedule</h3>
                    <p>Set up regular check-ins so your contacts know you're safe.</p>
                    <button className="setup-button" onClick={() => setShowSettings(true)}>
                        Set Up Check-Ins
                    </button>
                </div>
            ) : (
                <div className="checkin-content">
                    {/* Countdown Display */}
                    <div className={`countdown-display ${isOverdue ? 'overdue' : ''}`}>
                        <div className="countdown-label">
                            {isOverdue ? 'Check-in Overdue!' : 'Next check-in in'}
                        </div>
                        <div className="countdown-time">
                            {formatCountdown()}
                        </div>
                        {isOverdue && (
                            <div className="overdue-warning">
                                <AlertTriangle size={20} />
                                <span>Your contacts will be alerted soon!</span>
                            </div>
                        )}
                    </div>

                    {/* Check-In Button */}
                    <button
                        className={`checkin-button ${isOverdue ? 'urgent' : ''}`}
                        onClick={recordCheckIn}
                    >
                        <Check size={32} />
                        <span>I'm Safe</span>
                    </button>

                    {/* Status Info */}
                    <div className="schedule-info">
                        <div className="info-item">
                            <span className="label">Interval</span>
                            <span className="value">Every {schedule.interval_hours} hours</span>
                        </div>
                        <div className="info-item">
                            <span className="label">Status</span>
                            <span className={`value ${schedule.is_active ? 'active' : 'paused'}`}>
                                {schedule.is_active ? 'Active' : 'Paused'}
                            </span>
                        </div>
                        {schedule.last_check_in_at && (
                            <div className="info-item">
                                <span className="label">Last Check-In</span>
                                <span className="value">{new Date(schedule.last_check_in_at).toLocaleString()}</span>
                            </div>
                        )}
                    </div>

                    {/* Pause/Resume Button */}
                    <button className="toggle-pause-button" onClick={togglePause}>
                        {schedule.is_active ? (
                            <>
                                <Pause size={18} />
                                Pause Check-Ins
                            </>
                        ) : (
                            <>
                                <Play size={18} />
                                Resume Check-Ins
                            </>
                        )}
                    </button>
                </div>
            )}

            {/* Settings Modal */}
            {showSettings && (
                <div className="modal-overlay">
                    <div className="modal-content">
                        <h2>Check-In Settings</h2>

                        <div className="form-group">
                            <label>Check-In Interval</label>
                            <div className="interval-options">
                                {[6, 12, 24, 48].map((hrs) => (
                                    <button
                                        key={hrs}
                                        className={`interval-option ${intervalHours === hrs ? 'active' : ''}`}
                                        onClick={() => setIntervalHours(hrs)}
                                    >
                                        {hrs}h
                                    </button>
                                ))}
                            </div>
                            <p className="help-text">
                                How often you'll be reminded to check in.
                            </p>
                        </div>

                        <div className="modal-actions">
                            <button className="cancel-btn" onClick={() => setShowSettings(false)}>
                                Cancel
                            </button>
                            <button className="save-btn" onClick={createSchedule}>
                                <Check size={18} />
                                Save Settings
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
