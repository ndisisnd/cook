// expect: compiler Unsafe call on receiver of nullable type
package app

fun length(s: String?): Int = s.length
