package app

import kotlin.test.Test
import kotlin.test.assertEquals

class OrdersTest {
    @Test
    fun encodesText() {
        assertEquals("aGk=", encode("hi"))
    }
}
