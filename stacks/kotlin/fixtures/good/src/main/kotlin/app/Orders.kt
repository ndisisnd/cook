package app

import java.sql.Connection
import java.util.Base64
import javax.crypto.Cipher
import javax.net.ssl.HostnameVerifier

private const val TABLE = "orders"

@JvmInline
value class OrderId(
    val value: Long,
)

data class Order(
    val id: OrderId,
    val customer: String,
)

/** Safe forms that the floor must leave alone. */
class Orders(
    private val db: Connection,
) {
    fun find(id: OrderId): Order? =
        db.prepareStatement("SELECT id, customer FROM $TABLE WHERE id = ?").use { query ->
            query.setLong(1, id.value)
            query.executeQuery().use { rows ->
                if (rows.next()) Order(OrderId(rows.getLong(1)), rows.getString(2)) else null
            }
        }
}

fun gitStatus(): Process = ProcessBuilder("git", "status", "--short").start()

fun messageCipher(): Cipher = Cipher.getInstance("AES/GCM/NoPadding")

val internalHosts = HostnameVerifier { host, session -> host == session.peerHost }

@Suppress("UNCHECKED_CAST") // The caller checked the type tag.
fun names(raw: Any): List<String> = raw as List<String>

fun encode(text: String): String = Base64.getEncoder().encodeToString(text.toByteArray())
