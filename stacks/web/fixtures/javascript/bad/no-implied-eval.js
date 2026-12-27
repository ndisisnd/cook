// expect: lint no-implied-eval
export function later() {
  setTimeout('tick()', 10);
}
