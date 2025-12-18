
import { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Shield, AlertTriangle, ArrowLeft } from 'lucide-react';
import './GuardianConsole.css';

interface LogEntry {
    type: 'SCAN' | 'LOG' | 'ALERT' | 'REASONING';
    content: string;
    timestamp: string;
}

export function GuardianConsole() {
    const navigate = useNavigate();
    const [active, setActive] = useState(false);
    const [logs, setLogs] = useState<LogEntry[]>([]);
    const [currentThreat, setCurrentThreat] = useState<any>(null);
    const wsRef = useRef<WebSocket | null>(null);
    const logsEndRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        // Auto-scroll
        logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs]);

    const toggleGuardian = () => {
        if (active) {
            wsRef.current?.close();
            setActive(false);
            setLogs(prev => [...prev, { type: 'LOG', content: 'Guardian Deactivated.', timestamp: new Date().toISOString() }]);
        } else {
            setLogs(prev => [...prev, { type: 'LOG', content: 'Initializing Guardian Protocols...', timestamp: new Date().toISOString() }]);
            connectToGuardian();
        }
    };

    const connectToGuardian = () => {
        // Determine proper WS URL based on environment/port
        // Assuming backend is on localhost:8000 for local dev
        const wsUrl = 'ws://localhost:8000/api/v1/guardian/ws';

        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            setActive(true);
            setLogs(prev => [...prev, { type: 'LOG', content: 'Connection Established. Secure Channel Active.', timestamp: new Date().toISOString() }]);
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                setLogs(prev => [...prev, data]);

                if (data.type === 'ALERT') {
                    setCurrentThreat(data.content);
                }
            } catch (e) {
                console.error("Parse error", e);
            }
        };

        ws.onclose = () => {
            setActive(false);
            setLogs(prev => [...prev, { type: 'LOG', content: 'Connection Lost. Retrying...', timestamp: new Date().toISOString() }]);
        };

        wsRef.current = ws;
    };

    useEffect(() => {
        return () => {
            wsRef.current?.close();
        };
    }, []);

    return (
        <div className="guardian-page">
            <div className="guardian-overlay"></div>

            <div className="guardian-header">
                <button className="back-button" style={{ color: '#0f0', border: '1px solid #0f0', background: 'black' }} onClick={() => navigate(-1)}>
                    <ArrowLeft size={16} /> EXIT
                </button>
                <div className="guardian-title">
                    <Shield size={24} style={{ display: 'inline', marginRight: 10 }} />
                    THE GUARDIAN AI
                </div>
                <div className={`guardian-status ${active ? 'status-active' : 'status-standby'}`}>
                    {active ? '● LIVE MONITORING' : '○ STANDBY'}
                </div>
            </div>

            <div className="guardian-content">
                <div className="term-panel">
                    <div className="panel-title">// EVENT LOG</div>
                    <div className="log-feed">
                        {logs.map((log, i) => (
                            <div key={i} className={`log-entry log-${log.type}`}>
                                <span className="log-timestamp">[{new Date(log.timestamp).toLocaleTimeString()}]</span>
                                <span>{log.type === 'REASONING' ? `>> AI THOUGHT: ${log.content}` : log.content}</span>
                            </div>
                        ))}
                        <div ref={logsEndRef} />
                    </div>
                </div>

                <div className="side-panel">
                    <div className="threat-monitor">
                        <div className="threat-visualizer">
                            {active && <div className="radar-sweep"></div>}
                        </div>
                        <button
                            className="guardian-btn"
                            style={{
                                padding: '10px 20px',
                                background: active ? '#f00' : '#0f0',
                                color: active ? '#fff' : '#000',
                                border: 'none',
                                fontWeight: 'bold',
                                cursor: 'pointer'
                            }}
                            onClick={toggleGuardian}
                        >
                            {active ? 'DEACTIVATE' : 'ACTIVATE GUARDIAN'}
                        </button>

                        {currentThreat && (
                            <div className="threat-alert-box">
                                <AlertTriangle size={48} color="red" />
                                <h3>RISK DETECTED</h3>
                                <p style={{ fontSize: '1.2rem', fontWeight: 'bold' }}>{currentThreat.title}</p>
                                <p>{currentThreat.body}</p>
                                <div className="severity-badge">{currentThreat.severity}</div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
