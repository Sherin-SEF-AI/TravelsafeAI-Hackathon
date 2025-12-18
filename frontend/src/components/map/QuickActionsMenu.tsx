import { useState } from 'react';
import { Navigation, Scan, Share2, AlertTriangle, Layers } from 'lucide-react';
import './QuickActionsMenu.css';

interface QuickActionsMenuProps {
    onCenterUser: () => void;
    onSafetyScan: () => void;
    onShareLocation: () => void;
    onSOS?: () => void;
    onToggleStyle: () => void;
    currentStyle: 'streets' | 'satellite';
}

export function QuickActionsMenu({
    onCenterUser,
    onSafetyScan,
    onShareLocation,
    onSOS,
    onToggleStyle,
    
}: QuickActionsMenuProps) {
    const [expanded, setExpanded] = useState(false);

    return (
        <div className="quick-actions-container">
            {/* SOS Button - Always visible */}
            {onSOS && (
                <button className="sos-button" onClick={onSOS}>
                    <AlertTriangle size={24} />
                    <span>SOS</span>
                </button>
            )}

            {/* Expandable menu */}
            <div className={`quick-actions-menu ${expanded ? 'expanded' : ''}`}>
                {expanded && (
                    <>
                        <button className="action-button" onClick={onCenterUser} title="Current Location">
                            <Navigation size={20} />
                        </button>
                        <button className="action-button" onClick={onSafetyScan} title="Safety Scan">
                            <Scan size={20} />
                        </button>
                        <button className="action-button" onClick={onShareLocation} title="Share Location">
                            <Share2 size={20} />
                        </button>
                        <button className="action-button" onClick={onToggleStyle} title="Toggle Map Style">
                            <Layers size={20} />
                        </button>
                    </>
                )}

                <button
                    className={`expand-button ${expanded ? 'active' : ''}`}
                    onClick={() => setExpanded(!expanded)}
                >
                    <span className="plus-icon">{expanded ? '×' : '+'}</span>
                </button>
            </div>
        </div>
    );
}
