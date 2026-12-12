// expect: typecheck TS1294
export class Repo {
  constructor(private readonly url: string) {}

  describe(): string {
    return this.url;
  }
}
