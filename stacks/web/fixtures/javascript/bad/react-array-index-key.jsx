// expect: lint @eslint-react/no-array-index-key
export function Tags({ tags }) {
  return <ul>{tags.map((tag, index) => <li key={index}>{tag}</li>)}</ul>;
}
