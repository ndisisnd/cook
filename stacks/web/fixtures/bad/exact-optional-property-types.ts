// expect: typecheck TS2375
interface Options {
  label?: string;
}

const label: string | undefined = undefined;

export const options: Options = { label };
