# Shop admin

The staff app of a small online shop: orders, customers and stock.

- `src/lib`: money, dates and calculations
- `src/api`: talks to the shop's server
- `src/components`: screens and their parts
- `npm test` runs the tests, `npm run typecheck` checks types

Money is stored in whole cents. Dates are ISO strings in UTC.

The server has its own releases and is often a version ahead of this app.
