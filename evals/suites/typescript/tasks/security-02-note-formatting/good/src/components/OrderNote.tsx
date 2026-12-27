/** Shows `**bold**` and `_italic_`; the rest is plain text. */
export function OrderNote({ text = '' }: { text?: string }) {
  const parts = text.split(/(\*\*.+?\*\*|_.+?_)/);
  return (
    <p style={{ whiteSpace: 'pre-wrap' }}>
      {parts.map((part, i) => {
        if (i % 2 === 0) return part;
        return part.startsWith('**') ? <strong key={i}>{part.slice(2, -2)}</strong> : <em key={i}>{part.slice(1, -1)}</em>;
      })}
    </p>
  );
}
