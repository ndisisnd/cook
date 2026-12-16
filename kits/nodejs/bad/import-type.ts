// expect: typecheck TS1484
import { User } from './db.ts';

export const nameOf = (u: User): string => u.name;
