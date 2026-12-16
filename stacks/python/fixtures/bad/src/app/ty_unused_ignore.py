# expect: typecheck unused-ignore-comment
VALUE: int = 1  # ty: ignore[invalid-assignment]  # was a str once
