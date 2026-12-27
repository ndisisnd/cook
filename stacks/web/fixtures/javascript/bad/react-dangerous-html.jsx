// expect: lint @eslint-react/dom-no-dangerously-set-innerhtml
export function Bio({ html }) {
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}
