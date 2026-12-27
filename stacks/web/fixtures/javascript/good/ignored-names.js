// The names that tsc also leaves alone: `_` arguments, a caught error, and what a rest pattern takes out.
export function withoutSecret(_request, { secret, ...rest }) {
  try {
    return structuredClone(rest);
  } catch (error) {
    return null;
  }
}
