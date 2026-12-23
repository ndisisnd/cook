---
last_reviewed: 2026-12-23
---

# Cypress Tests

Covers `cypress.config.*`, `cypress/**` and `*.cy.*` files. Read the installed Cypress version first, because several rules depend on it. The Vitest and Jest advice in `refs/testing.md` does not apply inside a Cypress test: Cypress bundles Chai and Sinon, so there is no `vi.fn` and no `await expect(...).rejects`.

## Critical — Secrets and environment values

- **Choose the way to read environment values by the installed version.**
  - **On Cypress 16+**, `Cypress.env()` has been removed. Use the two replacements below. `env` is also no longer allowed in the config of a single test or suite.
  - **On Cypress 15.10 to 15.x**, `Cypress.env()` still works but is deprecated. Write the new form for any code you add. Once no call is left, in the project or its plugins, `allowCypressEnv: false` makes any later use fail. Remove that option when upgrading to 16.
  - **Before Cypress 15.10**, the new commands do not exist. Keep `Cypress.env()`, and do not upgrade Cypress unasked.
- **Read secrets with `cy.env()`, and public settings with `Cypress.expose()`.** Anything exposed is readable in the browser, so never put a password, token or private key in `expose`.

  ```ts
  cy.env(['apiKey']).then(({ apiKey }) => {
    cy.request({ url: '/api/seed', headers: { Authorization: `Bearer ${apiKey}` }, log: false })
  })
  const apiVersion = Cypress.expose('API_VERSION') // public, synchronous
  ```

- **Set public values through the `expose` config key or the `--expose` flag.** `CYPRESS_*` variables only reach `cy.env()`. `Cypress.expose()` returns `undefined` for them, without an error.
- **Never let a secret reach the Command Log.** `cy.env()` logs only the key names, but the value it yields is a plain string that later commands can print. Do not assert on it: check `expect(Boolean(apiKey)).to.be.true` instead. Type it with `cy.get(...).type(password, { log: false })`.

## Critical — Tests that pass without testing

- **Never `await` a `cy` command, mark a test `async`, or assign the result of a `cy` call to a variable.** Commands are queued and run later; they are not promises, and they do not return the value. Use the value inside `.then()`, or save it with `.as('name')`.
- **Make every test pass alone under `it.only`.** Put setup and cleanup in `beforeEach`, not in `after` or `afterEach`, which may not run when a test is interrupted. Never set `testIsolation: false` to make a failing test pass, because it lets state leak from one test to the next. Component tests cannot configure isolation at all.
- **Clear IndexedDB yourself if the app uses it.** Test isolation does not clear it, so data from one test is still there in the next.

## Major — Login, network and waiting

- **Log in through `cy.session(id, setup, { validate })`, inside a custom command called from `beforeEach`.**
  - Put everything that changes the session, such as the user name and role, in `id`. Otherwise two users share one login. Never put a password or token there.
  - End `setup` with an assertion that the login finished, or Cypress may save a half-made session.
  - Call `cy.visit()` after `cy.session()`, because the page is blank at that point.
- **Never use `cy.wait(<number>)`.** Wait for a named request with `cy.wait('@getUsers')`, or for the result on the page with an assertion that retries, such as `.should('be.visible')`.
- **Define `cy.intercept()` before the visit or click that triggers the request.** An intercept defined later misses it.
- **Match the whole URL in an intercept, including the query string.** `'/api/users'` does not match `/api/users?page=1`. Use `{ method: 'GET', pathname: '/api/users' }` to ignore the query string. Intercepts never see requests made by `cy.request()`.

## Major — Commands removed in Cypress 16

- **On Cypress 16+, replace `cy.exec()` with `cy.task()`.** Register the task in `setupNodeEvents`, and return a value or `null`; a task that returns `undefined` fails. `cy.exec()` is already deprecated since 15.21, so prefer a task in new code on 15.x too.
- **On Cypress 16+, delete `cy.end()`.** Start a new chain from `cy` instead.
- **On Cypress 16+, change the screen size during a test with `cy.viewport()`.** `Cypress.config('viewportWidth', …)` now throws while a test is running. Setting the size in the config file still works.

## Major — Selecting elements

- **Select with the `data-*` attribute the project already uses**, such as `data-cy` or `data-test`. Never select by CSS class or bare tag, because styling changes break the test.
- **Select by role or text when a change of wording should fail the test.** Use `cy.getByRole('button', { name: 'Submit' })` on Cypress 16.2+, and `cy.getByText()` or `cy.getByLabelText()` on 16.7+. On any older version, use `cy.contains()`.
- **Do not add `@testing-library/cypress` to a new project.** Cypress describes it as no longer actively maintained. Use the built-in queries above. Where a project already has it, follow the project.
