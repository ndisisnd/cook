import { useState, type FormEvent } from 'react';
import { updateCustomer } from '../api/customers';
import type { Customer } from '../types';

export function CustomerForm({ customer, onSaved }: { customer: Customer; onSaved: (customer: Customer) => void }) {
  const [name, setName] = useState(customer.name);
  const [email, setEmail] = useState(customer.email);
  const [problem, setProblem] = useState('');

  async function save(e: FormEvent) {
    e.preventDefault();
    if (!name) return setProblem('Name is required');
    if (!email.includes('@')) return setProblem('Email is not valid');
    try {
      const saved = await updateCustomer(customer.id, { name, email });
      onSaved(saved);
    } catch {
      setProblem('Saving failed');
    }
  }

  return (
    <form onSubmit={save} noValidate>
      <label>
        Name
        <input value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label>
        Email
        <input value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      {problem && <p role="alert">{problem}</p>}
      <button type="submit">Save</button>
    </form>
  );
}
