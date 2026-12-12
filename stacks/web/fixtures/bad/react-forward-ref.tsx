// expect: lint @eslint-react/no-forward-ref
import { forwardRef } from 'react';

export const Input = forwardRef<HTMLInputElement, { label: string }>(function Input({ label }, ref) {
  return <input aria-label={label} ref={ref} />;
});
