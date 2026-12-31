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

    /* ---------------- section: craftland | guild ---------------- */

    var section: String
        get() = s()?.getString("section", "craftland") ?: "craftland"
        set(v) { s()?.edit()?.putString("section", v)?.apply() }

    fun isGuild(): Boolean = section == "guild"

    fun isLike(): Boolean = section == "like"

    /** Like run me Craftland/Guild pool ke progress-wale accounts bhi use karo. */
    var likeUseOthers: Boolean
        get() = s()?.getBoolean("like_use_others", true) ?: true
        set(v) { s()?.edit()?.putBoolean("like_use_others", v)?.apply() }

    /* ---------------- Like Bots (target UID + likes) ---------------- */

    var likeTarget: String
        get() = s()?.getString("like_target", "") ?: ""
        set(v) { s()?.edit()?.putString("like_target", v)?.apply() }

    var likeCount: Int
        get() = s()?.getInt("like_count", 10) ?: 10
        set(v) { s()?.edit()?.putInt("like_count", v)?.apply() }

    var guildUid: String
        get() = s()?.getString("guild_uid", "") ?: ""
        set(v) { s()?.edit()?.putString("guild_uid", v)?.apply() }

    /** Guild me kitne accounts chalane hain (4,8,...,48 chips). */
    var guildCount: Int
        get() = s()?.getInt("guild_count", 4) ?: 4
        set(v) { s()?.edit()?.putInt("guild_count", v)?.apply() }

    var guildSquadSize: Int
        get() = s()?.getInt("guild_squad", 4) ?: 4
        set(v) { s()?.edit()?.putInt("guild_squad", v)?.apply() }

    var guildMaxSquads: Int
        get() = s()?.getInt("guild_max_squads", 4) ?: 4
        set(v) { s()?.edit()?.putInt("guild_max_squads", v)?.apply() }

    /** BR_RANK (BR Ranked) ya BR_CLASSIC (BR Classic). */
    var guildMode: String
        get() = s()?.getString("guild_mode", "BR_RANK") ?: "BR_RANK"
        set(v) { s()?.edit()?.putString("guild_mode", v)?.apply() }

    /** Generate/start par auto guild join (leader approval). */
    var guildAutoJoin: Boolean
        get() = s()?.getBoolean("guild_auto_join", true) ?: true
        set(v) { s()?.edit()?.putBoolean("guild_auto_join", v)?.apply() }

    /** More glory mode — ~1000 glory per 10 minutes. */
    var guildBoost: Boolean
        get() = s()?.getBoolean("guild_boost", true) ?: true
        set(v) { s()?.edit()?.putBoolean("guild_boost", v)?.apply() }
}
