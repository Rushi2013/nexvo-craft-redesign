package com.rushiapp.guild

import android.content.Context
import android.content.SharedPreferences

/** Tiny typed wrapper over SharedPreferences. */
object Prefs {

    private var sp: SharedPreferences? = null

    fun init(ctx: Context) {
        if (sp == null) {
            sp = ctx.applicationContext.getSharedPreferences("nexvo_prefs", Context.MODE_PRIVATE)
        }
    }

    private fun s(): SharedPreferences? = sp

    var token: String
        get() = s()?.getString("token", "") ?: ""
        set(v) { s()?.edit()?.putString("token", v)?.apply() }

    var theme: String
        get() = s()?.getString("theme", "dark") ?: "dark"
        set(v) { s()?.edit()?.putString("theme", v)?.apply() }

    var region: String
        get() = s()?.getString("region", "IND") ?: "IND"
        set(v) { s()?.edit()?.putString("region", v)?.apply() }

    var genCount: Int
        get() = s()?.getInt("gen_count", 10) ?: 10
        set(v) { s()?.edit()?.putInt("gen_count", v)?.apply() }

    var mapCode: String
        get() = s()?.getString("map_code", "") ?: ""
        set(v) { s()?.edit()?.putString("map_code", v)?.apply() }

    var perPage: Int
        get() = s()?.getInt("per_page", 10) ?: 10
        set(v) { s()?.edit()?.putInt("per_page", v)?.apply() }
}
