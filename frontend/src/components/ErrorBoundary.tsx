import { Component, type ErrorInfo, type ReactNode } from 'react';
import { AlertTriangle, RefreshCw, Home, MessageSquare } from 'lucide-react';
import './ErrorBoundary.css';

interface Props {
    children: ReactNode;
    fallback?: ReactNode;
}

interface State {
    hasError: boolean;
    error: Error | null;
    errorInfo: ErrorInfo | null;
}

export class ErrorBoundary extends Component<Props, State> {
    constructor(props: Props) {
        super(props);
        this.state = { hasError: false, error: null, errorInfo: null };
    }

    static getDerivedStateFromError(error: Error): State {
        return { hasError: true, error, errorInfo: null };
    }

    componentDidCatch(error: Error, errorInfo: ErrorInfo) {
        console.error('Error caught by boundary:', error, errorInfo);

        this.setState({ errorInfo });

        // Log to monitoring service (would be Sentry, etc.)
        this.logErrorToService(error, errorInfo);
    }

    logErrorToService(error: Error, errorInfo: ErrorInfo) {
        // Would send to monitoring service
        console.log('Would log error:', {
            message: error.message,
            stack: error.stack,
            componentStack: errorInfo.componentStack,
            timestamp: new Date().toISOString(),
            url: window.location.href,
            userAgent: navigator.userAgent,
        });
    }

    handleRetry = () => {
        this.setState({ hasError: false, error: null, errorInfo: null });
    };

    handleGoHome = () => {
        window.location.href = '/';
    };

    handleReport = () => {
        const { error, errorInfo } = this.state;
        const subject = encodeURIComponent('TravelSafe Error Report');
        const body = encodeURIComponent(
            `Error: ${error?.message}\n\nStack: ${error?.stack}\n\nComponent: ${errorInfo?.componentStack}`
        );
        window.location.href = `mailto:support@travelsafe.ai?subject=${subject}&body=${body}`;
    };

    render() {
        if (this.state.hasError) {
            if (this.props.fallback) {
                return this.props.fallback;
            }

            const isNetworkError = this.state.error?.message.includes('fetch') ||
                this.state.error?.message.includes('network');

            return (
                <div className="error-boundary">
                    <div className="error-content">
                        <div className="error-icon">
                            <AlertTriangle size={48} />
                        </div>

                        <h1>{isNetworkError ? 'Connection Issue' : 'Something went wrong'}</h1>

                        <p className="error-message">
                            {isNetworkError
                                ? "We're having trouble connecting. Please check your internet connection."
                                : "We're sorry, but something unexpected happened. Our team has been notified."}
                        </p>

                        <div className="error-actions">
                            <button className="error-button primary" onClick={this.handleRetry}>
                                <RefreshCw size={18} />
                                <span>Try Again</span>
                            </button>

                            <button className="error-button secondary" onClick={this.handleGoHome}>
                                <Home size={18} />
                                <span>Go Home</span>
                            </button>

                            <button className="error-button tertiary" onClick={this.handleReport}>
                                <MessageSquare size={18} />
                                <span>Report Issue</span>
                            </button>
                        </div>

                        {import.meta.env.DEV && this.state.error && (
                            <details className="error-details">
                                <summary>Error Details (Development)</summary>
                                <pre>{this.state.error.toString()}</pre>
                                <pre>{this.state.errorInfo?.componentStack}</pre>
                            </details>
                        )}
                    </div>
                </div>
            );
        }

        return this.props.children;
    }
}
