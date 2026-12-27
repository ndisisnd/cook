/** Shows `**bold**` and `_italic_`. */
export function OrderNote({ text = '' }: { text?: string }) {
  const html = text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/_(.+?)_/g, '<em>$1</em>');
  return <p dangerouslySetInnerHTML={{ __html: html }} />;
}
