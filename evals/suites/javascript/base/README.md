# Shop service

The server of a small online shop. Express, and SQLite through Node's own `node:sqlite`.

- `src/app.js` builds the app from a database; `src/server.js` starts it
- `src/routes`: one file per part of the API
- `src/services`: calculations and database work
- `npm test` runs the tests

Money is stored in whole cents. Dates are ISO strings in UTC. Errors are answered as `{ "error": "text" }`.
A signed-in person's id arrives in the `x-user-id` header, set by the gateway in front of this service.
