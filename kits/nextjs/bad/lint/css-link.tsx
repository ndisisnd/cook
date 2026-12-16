// expect: lint @next/next/no-css-tags
export function Styles() {
  return <link rel="stylesheet" href="/styles/site.css" />;
}
