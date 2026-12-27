package app

import android.webkit.WebView

fun bridge(
    view: WebView,
    api: Any,
) {
    view.addJavascriptInterface(api, "app")
}
