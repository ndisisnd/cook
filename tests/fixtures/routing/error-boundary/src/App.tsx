import { ErrorBoundary } from './components/ErrorBoundary';
import { Dashboard } from './Dashboard';

export function App() {
  return (
    <ErrorBoundary fallback={<p>Something went wrong.</p>}>
      <Dashboard />
    </ErrorBoundary>
  );
}
