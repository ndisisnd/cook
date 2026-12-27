// expect: floor tls-trust-all
package app

import java.security.cert.X509Certificate
import javax.net.ssl.X509TrustManager

class TrustAll : X509TrustManager {
    override fun checkClientTrusted(
        chain: Array<X509Certificate>,
        authType: String,
    ) = error("not a server")

    override fun checkServerTrusted(
        chain: Array<X509Certificate>,
        authType: String,
    ) {
    }

    override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
}
