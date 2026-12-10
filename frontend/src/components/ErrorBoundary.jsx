import { Component } from "react";

/**
 * React error boundary isolating module render failures without crashing the shell.
 */
export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected rendering error." };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="panel fs-error-boundary">
          <span className="eyebrow">Module recovery</span>
          <h3>Something went wrong in this view</h3>
          <p>{this.state.message}</p>
          <button
            type="button"
            className="fs-btn fs-btn--primary"
            onClick={() => this.setState({ hasError: false, message: "" })}
          >
            Reload module
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
