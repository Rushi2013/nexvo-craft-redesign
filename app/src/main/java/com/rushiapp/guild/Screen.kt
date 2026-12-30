package com.rushiapp.guild

import android.view.View
import org.json.JSONArray
import org.json.JSONObject

abstract class Screen(val a: MainActivity) {

    val p: Palette get() = a.p

    private var built: View? = null

    fun ensure(): View {
        var v = built
        if (v == null) {
            v = build()
            built = v
        }
        return v
    }

    abstract fun build(): View

    open fun onStatus(o: JSONObject) { }

    open fun onAccounts(arr: JSONArray) { }

    open fun onGen(o: JSONObject) { }
}

object Fmt {

    fun clock(sec: Int): String {
        val s = if (sec < 0) 0 else sec
        val h = s / 3600
        val m = (s % 3600) / 60
        val r = s % 60
        return pad(h) + ":" + pad(m) + ":" + pad(r)
    }

    private fun pad(v: Int): String = if (v < 10) "0$v" else "" + v

    fun num(v: Int): String {
        val s = Math.abs(v).toString()
        val out = StringBuilder()
        var c = 0
        for (i in s.length - 1 downTo 0) {
            out.append(s[i])
            c++
            if (c % 3 == 0 && i > 0) out.append(',')
        }
        return (if (v < 0) "-" else "") + out.reverse().toString()
    }

    fun region(o: JSONObject?): String {
        val r = o?.optString("region", "")?.trim()?.uppercase() ?: ""
        return if (r.isEmpty()) "IND" else r
    }

    fun regionName(code: String): String = when (code) {
        "IND" -> "India"
        "BD" -> "Bangladesh"
        "ID" -> "Indonesia"
        "SG" -> "Singapore"
        "PK" -> "Pakistan"
        "ME" -> "Middle East"
        "VN" -> "Vietnam"
        "TH" -> "Thailand"
        "BR" -> "Brazil"
        "SAC" -> "South America"
        "ALL" -> "All Servers"
        else -> "India"
    }

    val regions = listOf("IND", "BD", "ID", "SG", "PK", "ME", "VN", "TH", "BR", "SAC", "ALL")

    val presets = listOf(10, 25, 40, 80, 100, 150, 200, 400, 500)

    /** Guild Glory account chips: 4, 8, 12 … 48 */
    val guildPresets = listOf(4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48)

    fun dur(sec: Int): String {
        val s = if (sec < 0) 0 else sec
        val h = s / 3600
        val m = (s % 3600) / 60
        if (h > 0) return h.toString() + "h " + m + "m"
        if (m > 0) return m.toString() + "m " + (s % 60) + "s"
        return s.toString() + "s"
    }
}
