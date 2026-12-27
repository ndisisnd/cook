// expect: compiler 'when' expression must be exhaustive
package app

enum class State { OPEN, CLOSED }

fun label(s: State): String =
    when (s) {
        State.OPEN -> "open"
    }
