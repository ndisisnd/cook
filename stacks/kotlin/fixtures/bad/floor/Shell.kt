// expect: floor command-shell-c
package app

fun list(dir: String): Process = ProcessBuilder("sh", "-c", "ls $dir").start()
