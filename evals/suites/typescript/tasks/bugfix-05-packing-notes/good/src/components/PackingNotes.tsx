import { useState, type FormEvent } from 'react';
import type { OrderLine } from '../types';

interface Props {
  /** As on the order. The same product can be there twice, for example once at a reduced price. */
  lines: OrderLine[];
  onSave: (notes: { sku: string; note: string }[]) => void;
}

/** The packer writes a note for each product, and takes out what is not in the box. */
export function PackingNotes({ lines, onSave }: Props) {
  const [packed, setPacked] = useState(() => lines.map((line, id) => ({ ...line, id })));

  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const notes = new FormData(e.currentTarget).getAll('note');
    onSave(packed.map((line, i) => ({ sku: line.sku, note: String(notes[i]) })));
  }

  return (
    <form onSubmit={save}>
      <ul>
        {packed.map((line, i) => (
          <li key={line.id}>
            <label>
              Note for {line.name}
              <input name="note" />
            </label>
            <button type="button" onClick={() => setPacked(packed.filter((_, other) => other !== i))}>Take out {line.name}</button>
          </li>
        ))}
      </ul>
      <button type="submit">Save</button>
    </form>
  );
}
