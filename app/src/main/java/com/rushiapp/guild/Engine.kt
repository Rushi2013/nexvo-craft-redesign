package com.rushiapp.guild

import android.content.Context
import android.util.Log
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.net.HttpURLConnection
import java.net.URL

/**
 * Owns the embedded Python runtime. The real scripts (ui_server.py + engine)
 * are started exactly the same way as before; only the UI layer changed.
 */
object Engine {

    @Volatile var port: Int = 0
    @Volatile var started: Boolean = false
    @Volatile var lastError: String = ""

    private var booting = false

    fun dataDir(ctx: Context): String {
        val d = java.io.File(ctx.filesDir, "nexvo_data")
        if (!d.exists()) d.mkdirs()
        return d.absolutePath
    }

    fun start(
        ctx: Context,
        status: (String) -> Unit,
        done: (Boolean) -> Unit
    ) {
        if (started && port > 0) {
            done(true)
            return
        }
        if (booting) return
        booting = true
        val app = ctx.applicationContext
        Thread {
            @Suppress("UNUSED_VARIABLE")
            val ok = bootBlocking(app, status, done)
        }.start()
    }

    private fun bootBlocking(
        app: Context,
        status: (String) -> Unit,
        done: (Boolean) -> Unit
    ): Boolean {

        var ok = false
        try {
            status("PYTHON ENGINE LOAD HO RAHA HAI…")
            if (!Python.isStarted()) {
                Python.start(AndroidPlatform(app))
            }
            val entry = Python.getInstance().getModule("entry")

            status("CONTROL SERVER START HO RAHA HAI…")
            launch(entry, app)

            var p = waitPort(entry, 28)
            if (p <= 0) {
                status("RETRY · SERVER DOBARA START…")
                try { entry.callAttr("reset") } catch (e: Exception) { }
                launch(entry, app)
                p = waitPort(entry, 24)
            }

            if (p <= 0) {
                lastError = lastPyError(entry).ifBlank { "Python server start nahi hua" }
                booting = false
                done(false)
                return false
            }

            port = p
            status("SERVER READY · CONNECT…")
            for (i in 0 until 40) {
                if (probe("/api/license")) { ok = true; break }
                Thread.sleep(300)
            }
            if (!ok) lastError = "Server port " + p + " par jawab nahi de raha"
            started = ok
            if (ok) lastError = ""
        } catch (t: Throwable) {
            lastError = Log.getStackTraceString(t)
            ok = false
        }
        booting = false
        done(ok)
        return ok
    }

    private fun launch(entry: com.chaquo.python.PyObject, app: Context) {
        try {
            entry.callAttr("start", 8765, dataDir(app), "", "")
        } catch (t: Throwable) {
            lastError = Log.getStackTraceString(t)
        }
    }

    private fun waitPort(entry: com.chaquo.python.PyObject, tries: Int): Int {
        for (i in 0 until tries) {
            try {
                val v = entry.callAttr("get_port")?.toString()?.trim() ?: "0"
                val p = v.toDoubleOrNull()?.toInt() ?: 0
                if (p > 0) return p
            } catch (e: Exception) { }
            try {
                val err = lastPyError(entry)
                if (err.isNotBlank()) return 0
            } catch (e: Exception) { }
            Thread.sleep(350)
        }
        return 0
    }

    private fun lastPyError(entry: com.chaquo.python.PyObject): String {
        return try {
            entry.callAttr("get_error")?.toString()?.trim() ?: ""
        } catch (e: Exception) {
            ""
        }
    }

    fun probe(path: String): Boolean {
        var conn: HttpURLConnection? = null
        return try {
            val url = URL(base() + path)
            conn = url.openConnection() as HttpURLConnection
            conn.connectTimeout = 4000
            conn.readTimeout = 6000
            conn.requestMethod = "GET"
            conn.setRequestProperty("Accept", "application/json")
            val code = conn.responseCode
            code in 200..499
        } catch (t: Throwable) {
            false
        } finally {
            try { conn?.disconnect() } catch (e: Exception) { }
        }
    }

    fun base(): String = "http://127.0.0.1:" + port
}
