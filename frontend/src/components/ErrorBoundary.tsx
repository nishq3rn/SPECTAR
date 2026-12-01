import { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('SPECTAR HMI ErrorBoundary caught exception:', error, errorInfo);
  }

  public render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }
      return (
        <div className="bg-space-surface border border-status-critical/40 rounded-xl p-8 max-w-lg mx-auto my-12 text-center shadow-2xl">
          <div className="w-12 h-12 mx-auto rounded-full bg-status-critical/10 border border-status-critical flex items-center justify-center text-status-critical mb-3">
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <h3 className="text-lg font-bold text-ice-primary mb-2">Interface Render Boundary Caught Exception</h3>
          <p className="text-xs font-mono text-ice-muted mb-4">{this.state.error?.message || 'An unexpected rendering error occurred'}</p>
          <button
            onClick={() => this.setState({ hasError: false, error: null })}
            className="px-4 py-2 bg-space-elevated hover:bg-space-dark border border-border-hairline rounded font-mono text-xs text-ice-primary transition-all"
          >
            Reset Component View
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
