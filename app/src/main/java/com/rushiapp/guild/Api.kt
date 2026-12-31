package com.rushiapp.guild

import android.os.Handler
import android.os.Looper
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

/**
 * Thin HTTP client for the bundled Python control server (127.0.0.1).
 * Every call runs on a worker thread and the callback is delivered on the
 * main thread, so callers can touch views directly.
 */
object Api {

    val ADMIN_USER = "admin"
    val ADMIN_PASS = "craftland123"

    private val pool = Executors.newFixedThreadPool(4)
    private val main = Handler(Looper.getMainLooper())

    @Volatile
    var token: String = ""

    fun base(): String = "http://127.0.0.1:" + Engine.port

    /** Active section — har request ke saath mode= bhejta hai. */
    fun modeParam(): String = "mode=" + when {
        Prefs.section == "like" -> "like"
        Prefs.isGuild() -> "guild"
        else -> "craftland"
    }

    private fun withMode(path: String): String {
        val sep = if (path.contains("?")) "&" else "?"
        return path + sep + modeParam()
    }

    private fun call(method: String, path: String, body: String?): Pair<Int, JSONObject?> {
        var conn: HttpURLConnection? = null
        try {
            val url = URL(base() + path)
            conn = url.openConnection() as HttpURLConnection
            conn.requestMethod = method
            conn.connectTimeout = 7000
            conn.readTimeout = 30000
            conn.useCaches = false
            conn.setRequestProperty("Accept", "application/json")
            if (token.isNotEmpty()) conn.setRequestProperty("X-Auth-Token", token)
            if (body != null) {
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "application/json")
                conn.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
            }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val text = try {
                stream?.bufferedReader()?.use { it.readText() } ?: ""
            } catch (e: Exception) {
                ""
            }
            val json = try {
                if (text.isBlank()) null else JSONObject(text)
            } catch (e: Exception) {
                null
            }
            return code to json
        } catch (t: Throwable) {
            return -1 to null
        } finally {
            try { conn?.disconnect() } catch (e: Exception) { }
        }
    }

    /** Mode-aware request (active section ka data). */
    fun request(
        method: String,
        path: String,
        body: JSONObject?,
        cb: (Int, JSONObject?) -> Unit
    ) = raw(method, withMode(path), body, cb)

    /** Bina mode ke request — dono sections ki info (floating window) ke liye. */
    fun raw(
        method: String,
        path: String,
        body: JSONObject?,
        cb: (Int, JSONObject?) -> Unit
    ) {
        pool.execute {
            val res = call(method, path, body?.toString())
            main.post { cb(res.first, res.second) }
        }
    }

    fun get(path: String, cb: (Int, JSONObject?) -> Unit) = request("GET", path, null, cb)

    fun getRaw(path: String, cb: (Int, JSONObject?) -> Unit) = raw("GET", path, null, cb)

    fun post(path: String, body: JSONObject, cb: (Int, JSONObject?) -> Unit) =
        request("POST", path, body, cb)

    fun postRaw(path: String, body: JSONObject, cb: (Int, JSONObject?) -> Unit) =
        raw("POST", path, body, cb)

    fun login(cb: (Boolean) -> Unit) {
        val body = JSONObject()
        try {
            body.put("username", ADMIN_USER)
            body.put("password", ADMIN_PASS)
        } catch (e: Exception) { }
        request("POST", "/api/login", body) { code, json ->
            val t = json?.optString("token", "") ?: ""
            if (code == 200 && t.isNotEmpty()) {
                token = t
                Prefs.token = t
                cb(true)
            } else {
                cb(false)
            }
        }
    }

    /** Makes sure we hold a valid token before polling. */
    fun auth(cb: (Boolean) -> Unit) {
        token = Prefs.token
        get("/api/status") { code, _ ->
            if (code == 200) cb(true) else login { ok -> cb(ok) }
        }
    }

    fun arr(o: JSONObject?, key: String): JSONArray = o?.optJSONArray(key) ?: JSONArray()

    fun num(o: JSONObject?, key: String, def: Int = 0): Int = o?.optInt(key, def) ?: def

    fun str(o: JSONObject?, key: String, def: String = ""): String = o?.optString(key, def) ?: def
}
