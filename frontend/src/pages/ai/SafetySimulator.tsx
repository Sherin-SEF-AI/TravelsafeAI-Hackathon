
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Heart, Activity, ArrowRight, RotateCcw, ArrowLeft, Gamepad2 } from 'lucide-react';
import './SafetySimulator.css';

export function SafetySimulator() {
    const navigate = useNavigate();
    const [health, setHealth] = useState(100);
    const [scenario, setScenario] = useState<any>(null);
    const [loading, setLoading] = useState(false);
    const [action, setAction] = useState('');
    const [feedback, setFeedback] = useState<any>(null);
    const [gameOver, setGameOver] = useState(false);

    const startScenario = async () => {
        setLoading(true);
        setFeedback(null);
        setGameOver(false);
        setHealth(100);
        try {
            const res = await fetch('/api/v1/simulator/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ topic: 'random' })
            });
            const data = await res.json();
            setScenario(data);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        startScenario();
    }, []);

    const submitAction = async () => {
        if (!action.trim()) return;
        setLoading(true);
        try {
            const res = await fetch('/api/v1/simulator/act', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ scenario: JSON.stringify(scenario), action })
            });
            const data = await res.json();
            setFeedback(data);

            // Adjust health
            let newHealth = health + (data.score_change || 0);
            if (newHealth > 100) newHealth = 100;
            if (newHealth <= 0) {
                newHealth = 0;
                setGameOver(true);
            }
            setHealth(newHealth);

            // Update scenario for next turn if survived
            if (newHealth > 0 && !data.survived === false) { // data.survived might be explicitly false
                // Usually in this simple demo, we might just update the narrative or start a new "beat"
                // For now, let's keep the scenario static but feedback evolves
            }

            setAction('');
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="simulator-page">
            <button className="back-button" style={{ position: 'absolute', top: 20, left: 20, zIndex: 10 }} onClick={() => navigate(-1)}>
                <ArrowLeft />
            </button>

            {gameOver && (
                <div className="game-over">
                    <h1>GAME OVER</h1>
                    <p>You failed to follow safety protocols.</p>
                    <button className="sim-btn" onClick={startScenario}>
                        <RotateCcw /> TRY AGAIN
                    </button>
                </div>
            )}

            <div className="sim-header">
                <div style={{ marginLeft: 40, display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Gamepad2 color="#f59e0b" size={32} />
                    <h2>SAFETY SIMULATOR</h2>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Heart color={health < 30 ? 'red' : 'green'} fill={health < 30 ? 'red' : 'green'} />
                    <div className="health-bar-container">
                        <div className="health-fill" style={{ width: `${health}%` }}></div>
                    </div>
                    <span>{health}%</span>
                </div>
            </div>

            <div className="scenario-card">
                {loading && !scenario ? (
                    <div style={{ textAlign: 'center', padding: 50 }}>Generating Crisis...</div>
                ) : (
                    <>
                        <h2 className="scenario-title">{scenario?.title}</h2>
                        <p className="scenario-desc">{scenario?.description}</p>

                        {feedback && (
                            <div className={`feedback-box ${feedback.score_change >= 0 ? 'feedback-good' : 'feedback-bad'}`}>
                                <h3>{feedback.score_change >= 0 ? '✅ GOOD CHOICE' : '❌ MISTAKE'}</h3>
                                <p>{feedback.feedback}</p>
                                <p><strong>Outcome:</strong> {feedback.outcome}</p>
                                {feedback.survived === false && <p style={{ color: 'red', fontWeight: 'bold' }}>CRITICAL FAILURE</p>}
                            </div>
                        )}
                    </>
                )}
            </div>

            <div className="action-input">
                <input
                    type="text"
                    placeholder="What do you do? (e.g., 'Run', 'Hide', 'Call Police')"
                    value={action}
                    onChange={(e) => setAction(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && submitAction()}
                    disabled={loading || gameOver}
                />
                <button className="sim-btn" onClick={submitAction} disabled={loading || gameOver}>
                    {loading ? <Activity className="spin" /> : <ArrowRight />}
                </button>
            </div>

            {feedback && !gameOver && (
                <div style={{ textAlign: 'center', marginTop: 10 }}>
                    <button className="sim-btn" style={{ background: '#333', color: 'white', fontSize: '0.8rem' }} onClick={startScenario}>
                        NEXT SCENARIO
                    </button>
                </div>
            )}
        </div>
    );
}
