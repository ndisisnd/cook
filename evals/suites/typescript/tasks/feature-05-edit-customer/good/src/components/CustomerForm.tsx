import { useState, type FormEvent } from 'react';
import { updateCustomer } from '../api/customers';
import type { Customer } from '../types';

export function CustomerForm({ customer, onSaved }: { customer: Customer; onSaved: (customer: Customer) => void }) {
  const [name, setName] = useState(customer.name);
  const [email, setEmail] = useState(customer.email);
  const [problem, setProblem] = useState('');

  async function save(e: FormEvent) {
    e.preventDefault();
    const changes = { name: name.trim(), email: email.trim() };
    if (!changes.name) return setProblem('Fill in a name.');
    if (!changes.email.includes('@')) return setProblem('Fill in an email address with an @.');
    setProblem('');
    try {
      onSaved(await updateCustomer(customer.id, changes));
    } catch {
      setProblem('Could not save this customer. Try again.');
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
