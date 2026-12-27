// expect: lint MissingSuperCall, NewApi
package app.sample

import android.app.Activity
import android.content.Context

class TwoProblems : Activity() {
    override fun onStop() {
    }

    fun runLater(context: Context) {
        context.mainExecutor.execute { }
    }
}
