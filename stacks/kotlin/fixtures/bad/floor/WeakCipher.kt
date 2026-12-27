// expect: floor weak-cipher
package app

import javax.crypto.Cipher

fun cipher(): Cipher = Cipher.getInstance("AES")
