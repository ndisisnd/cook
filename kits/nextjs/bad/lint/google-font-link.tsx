// expect: lint @next/next/no-page-custom-font
export function Fonts() {
  return <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter&display=swap" />;
}
