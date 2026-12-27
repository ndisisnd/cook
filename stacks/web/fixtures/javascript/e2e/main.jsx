import { createRoot } from 'react-dom/client';
import { Counter } from './counter.jsx';

const root = document.querySelector('#root');
if (root) createRoot(root).render(<Counter label="Clicks" />);
