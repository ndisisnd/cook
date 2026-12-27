package app

import io.ktor.server.application.Application
import io.ktor.server.application.install
import io.ktor.server.plugins.cors.routing.CORS

fun Application.cors() {
    install(CORS) {
        anyHost()
        allowCredentials = true
    }
}
