<!-- Hand-maintained routing index. Read in place by scripts/cook_route.py (STACK_SHELVES); stack setup does not copy it. -->
# go Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **go** | `**/*.go`, `go.mod`, `go.work`, `.golangci.*` | golang, goroutine, goroutines, go.mod, go.sum, go.work, golangci-lint, gofmt, goimports, govulncheck |
| go → http ref | `content:http.ResponseWriter`, `content:http.Handler`, `content:http.Server`, `content:http.NewServeMux`, `content:http.ListenAndServe`, `content:httptest.`, `content:github.com/go-chi/chi`, `content:github.com/gin-gonic/gin`, `content:github.com/labstack/echo`, `content:github.com/gofiber/fiber`, `content:github.com/gorilla/mux` | net/http, http.ServeMux, http.HandlerFunc |
| go → sql ref | `content:database/sql`, `content:github.com/jackc/pgx`, `content:github.com/jmoiron/sqlx`, `content:gorm.io/gorm` | database/sql, pgx, sqlx, gorm |

> The vocabulary tag is `golang`, never `go`: a tag's own name matches, and "make it go faster" is not a Go task. For the same reason, never add gin, echo, chi, fiber, mux, cobra, context or channel as keywords; frameworks are recognised by their import path.
> `sqlx` is also a Rust crate, so it is not a vocabulary alias.
> Load `<SKILLS>/../stacks/go/SKILL.md` for any `.go` file.
> Load `<SKILLS>/../stacks/go/refs/http.md` for HTTP servers, handlers and JSON bodies, and `<SKILLS>/../stacks/go/refs/sql.md` for `database/sql`, pgx, sqlx or GORM.
