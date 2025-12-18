import './SafetyScore.css'

interface SafetyScoreProps {
    data: {
        overall_score: number
        risk_level: string
        scores: {
            crime: number
            health: number
            political_stability: number
            infrastructure: number
            natural_disaster: number
        }
        factors: Array<{
            category: string
            type: string
            severity: string
            description: string
        }>
        temporal_adjustment?: {
            period: string
            message: string
            modifier: number
        }
    }
}

export default function SafetyScore({ data }: SafetyScoreProps) {
    const getScoreColor = (score: number) => {
        if (score >= 80) return 'var(--safety-safe)'
        if (score >= 60) return 'var(--safety-caution)'
        if (score >= 40) return 'var(--safety-warning)'
        return 'var(--safety-danger)'
    }

    const getRiskLabel = (level: string) => {
        const labels: Record<string, string> = {
            low: 'Low Risk',
            moderate: 'Moderate Risk',
            high: 'High Risk',
            critical: 'Critical Risk'
        }
        return labels[level] || level
    }

    const categoryLabels: Record<string, string> = {
        crime: 'Crime Safety',
        health: 'Health & Medical',
        political_stability: 'Political Stability',
        infrastructure: 'Infrastructure',
        natural_disaster: 'Natural Disaster'
    }

    const categoryIcons: Record<string, string> = {
        crime: '🚔',
        health: '🏥',
        political_stability: '⚖️',
        infrastructure: '🏗️',
        natural_disaster: '🌪️'
    }

    return (
        <div className="safety-score">
            {/* Main Score Circle */}
            <div className="score-main">
                <div
                    className="score-circle"
                    style={{
                        '--score-color': getScoreColor(data.overall_score),
                        '--score-percent': `${data.overall_score}%`
                    } as React.CSSProperties}
                >
                    <div className="score-value">{data.overall_score}</div>
                    <div className="score-label">/ 100</div>
                </div>
                <div className={`risk-badge risk-${data.risk_level}`}>
                    {getRiskLabel(data.risk_level)}
                </div>
            </div>

            {/* Category Breakdown */}
            <div className="score-categories">
                {Object.entries(data.scores).map(([key, value]) => (
                    <div key={key} className="category-item">
                        <div className="category-header">
                            <span className="category-icon">{categoryIcons[key]}</span>
                            <span className="category-name">{categoryLabels[key]}</span>
                            <span
                                className="category-value"
                                style={{ color: getScoreColor(value) }}
                            >
                                {value}
                            </span>
                        </div>
                        <div className="category-bar">
                            <div
                                className="category-fill"
                                style={{
                                    width: `${value}%`,
                                    background: getScoreColor(value)
                                }}
                            />
                        </div>
                    </div>
                ))}
            </div>

            {/* Temporal Info */}
            {data.temporal_adjustment && (
                <div className="temporal-info">
                    <span className="temporal-icon">🕐</span>
                    <span>{data.temporal_adjustment.message}</span>
                </div>
            )}

            {/* Key Factors */}
            {data.factors.length > 0 && (
                <div className="factors-section">
                    <h4>Key Factors</h4>
                    <div className="factors-list">
                        {data.factors.slice(0, 3).map((factor, i) => (
                            <div
                                key={i}
                                className={`factor-item factor-${factor.type}`}
                            >
                                <span className="factor-indicator">
                                    {factor.type === 'positive' ? '✓' : factor.type === 'warning' ? '⚠' : '✕'}
                                </span>
                                <span className="factor-text">{factor.description}</span>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    )
}
