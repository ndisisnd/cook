// expect: lint @next/next/no-img-element
export function Avatar() {
  return <img src="/me.png" alt="Me" width={40} height={40} />;
}
