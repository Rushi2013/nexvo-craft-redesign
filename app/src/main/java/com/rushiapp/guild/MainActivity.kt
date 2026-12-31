package com.rushiapp.guild

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject

class MainActivity : Activity() {

    lateinit var p: Palette
    private var themeName: String = "dark"

    /* data cache */
    var status: JSONObject? = null            // active section ka status
    var craftlandStatus: JSONObject? = null
    var guildStatus: JSONObject? = null
    var accounts: JSONArray = JSONArray()
    var gen: JSONObject? = null

    private var root: FrameLayout? = null
    private var content: FrameLayout? = null
    private var tabBar: LinearLayout? = null
    private var toastHost: FrameLayout? = null
    private var splash: FrameLayout? = null
    private var splashStatus: TextView? = null
    private var netBanner: TextView? = null

    /* Logs: dono sections ke apne logs (mode ke hisaab se dikhte hain). */
    private val logStore = HashMap<String, ArrayList<String>>()
    private val logSeq = HashMap<String, Int>()

    fun logsOf(mode: String): ArrayList<String> = logStore.getOrPut(mode) { ArrayList() }

    val logLines: ArrayList<String> get() = logsOf(Prefs.section)

    fun clearLogsFor(mode: String) {
        logsOf(mode).clear()
        logSeq[mode] = 0
    }

    fun resetModeCache(mode: String) {
        logSeq[mode] = 0
    }

    private var tabIndex = 0
    private var booted = false
    private var failStreak = 0

    lateinit var home: HomeScreen
    lateinit var accs: AccountsScreen
    lateinit var settings: SettingsScreen
    lateinit var like: LikeScreen

    /* Like Bots section ka apna status (alag section, alag logs) */
    var likeStatus: JSONObject? = null
    var likeState: JSONObject? = null

    private val handler = Handler(Looper.getMainLooper())

    private fun applyStatus(mode: String, o: JSONObject) {
        if (mode == "guild") guildStatus = o
        else if (mode == "like") likeStatus = o
        else craftlandStatus = o
        if (Prefs.section == mode) {
            status = o
            dispatchStatus()
        }
        if (Floating.isShowing) Floating.update(this)
    }

    private val pollStatus = object : Runnable {
        override fun run() {
            Api.raw("GET", "/api/status?mode=craftland", null) { code, o ->
                if (code == 200 && o != null) {
                    failStreak = 0
                    applyStatus("craftland", o)
                    showBanner(false, "")
                } else {
                    failStreak++
                    if (failStreak >= 3) showBanner(true, "Server se connection toot gaya — retry…")
                }
            }
            Api.raw("GET", "/api/status?mode=guild", null) { code, o ->
                if (code == 200 && o != null) applyStatus("guild", o)
            }
            Api.raw("GET", "/api/status?mode=like", null) { code, o ->
                if (code == 200 && o != null) applyStatus("like", o)
            }
            Api.raw("GET", "/api/like?mode=like", null) { code, o ->
                if (code == 200 && o != null) {
                    likeState = o
                    if (Prefs.section == "like") dispatchLike()
                }
            }
            handler.postDelayed(this, 1600)
        }
    }

    private val pollAccounts = object : Runnable {
        override fun run() {
            Api.get("/api/accounts") { code, o ->
                if (code == 200 && o != null) {
                    accounts = Api.arr(o, "accounts")
                    dispatchAccounts()
                }
            }
            handler.postDelayed(this, 5000)
        }
    }

    private val pollGen = object : Runnable {
        override fun run() {
            if (tabIndex == 0) {
                Api.get("/api/generate-accounts") { code, o ->
                    if (code == 200 && o != null) {
                        gen = o
                        dispatchGen()
                    }
                }
            }
            handler.postDelayed(this, 1400)
        }
    }

    private fun pollLogsFor(mode: String) {
        val since = logSeq[mode] ?: 0
        Api.raw("GET", "/api/logs?mode=" + mode + "&since=" + since, null) { code, o ->
            if (code == 200 && o != null) {
                val arr = o.optJSONArray("logs")
                if (arr != null && arr.length() > 0) {
                    val store = logsOf(mode)
                    for (i in 0 until arr.length()) {
                        val it = arr.optJSONObject(i) ?: continue
                        val id = it.optInt("id", 0)
                        if (id > (logSeq[mode] ?: 0)) logSeq[mode] = id
                        val ts = it.optString("ts", "")
                        val txt = it.optString("text", "")
                        if (txt.isNotBlank()) {
                            store.add((if (ts.isBlank()) "" else ts + "  ") + txt)
                            while (store.size > 400) store.removeAt(0)
                        }
                    }
                    if (tabIndex == 0 && Prefs.section == mode) {
                        if (mode == "like") like.onLogs(store) else home.onLogs(store)
                    }
                    if (Floating.isShowing) Floating.update(this@MainActivity)
                }
            }
        }
    }

    private val pollLogs = object : Runnable {
        override fun run() {
            pollLogsFor("craftland")
            pollLogsFor("guild")
            pollLogsFor("like")
            handler.postDelayed(this, 1500)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Prefs.init(this)
        themeName = Prefs.theme
        p = Theme.palette(themeName)
        applyWindowTheme()
        home = HomeScreen(this)
        accs = AccountsScreen(this)
        like = LikeScreen(this)
        settings = SettingsScreen(this)
        buildShell()
        bootEngine()
    }

    /* ------------------------------------------------------------ window/ui */

    private fun applyWindowTheme() {
        try {
            window.statusBarColor = p.bgTop
            window.navigationBarColor = p.bgBottom
            if (Build.VERSION.SDK_INT >= 23) {
                var flags = window.decorView.systemUiVisibility
                flags = if (p.light) flags or View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                else flags and View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR.inv()
                window.decorView.systemUiVisibility = flags
            }
        } catch (e: Exception) { }
    }

    private fun buildShell() {
        val r = FrameLayout(this)
        r.background = UI.backdrop(this, p)

        val c = FrameLayout(this)
        r.addView(c, FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT
        ))

        val tb = buildTabBar()
        val tbLp = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        tbLp.gravity = Gravity.BOTTOM
        r.addView(tb, tbLp)

        val banner = UI.text(this, "", 11.5f, Color.WHITE, true)
        banner.setBackgroundColor(p.red)
        banner.setPadding(dp(14f), dp(8f), dp(14f), dp(8f))
        banner.visibility = View.GONE
        banner.gravity = Gravity.CENTER
        val bLp = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        bLp.gravity = Gravity.TOP
        r.addView(banner, bLp)

        val th = FrameLayout(this)
        r.addView(th, FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT
        ))

        setContentView(r)
        root = r
        content = c
        tabBar = tb
        toastHost = th
        netBanner = banner

        if (!booted) buildSplash()
        showTab(0, true)
    }

    private fun buildTabBar(): LinearLayout {
        val bar = LinearLayout(this)
        bar.orientation = LinearLayout.HORIZONTAL
        bar.gravity = Gravity.CENTER
        bar.setPadding(dp(10f), dp(8f), dp(10f), dp(10f))
        bar.background = UI.rounded(this, UI.alpha(p.card2, 0.96f), 24f, p.stroke, 1f)
        bar.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply {
            bottomMargin = dp(10f)
            leftMargin = dp(10f)
            rightMargin = dp(10f)
        }
        val holder = LinearLayout(this)
        holder.orientation = LinearLayout.VERTICAL
        holder.setPadding(dp(10f), 0, dp(10f), 0)
        holder.addView(bar)
        return holder
    }

    private fun refreshTabBar() {
        val holder = tabBar ?: return
        val bar = holder.getChildAt(0) as? LinearLayout ?: return
        bar.removeAllViews()
        val items = listOf(
            Triple(GlyphView.G.HOME, "Home", 0),
            Triple(GlyphView.G.USERS, "Accounts", 1),
            Triple(GlyphView.G.GEAR, "Settings", 2)
        )
        for (item in items) {
            val index = item.third
            val wrap = LinearLayout(this)
            wrap.orientation = LinearLayout.HORIZONTAL
            wrap.gravity = Gravity.CENTER
            wrap.setPadding(dp(12f), dp(10f), dp(12f), dp(10f))
            val active = index == tabIndex
            wrap.background = if (active)
                UI.grad(this, p.accent1, p.accent2, 18f)
            else UI.rounded(this, Color.TRANSPARENT, 18f)
            val g = GlyphView(this)
            g.set(item.first, if (active) p.onAccent else p.muted)
            val gs = dp(18f)
            g.layoutParams = LinearLayout.LayoutParams(gs, gs)
            wrap.addView(g)
            val t = UI.text(this, item.second, 11.5f, if (active) p.onAccent else p.muted, true)
            val lp = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
            )
            lp.leftMargin = dp(6f)
            t.layoutParams = lp
            wrap.addView(t)
            wrap.isClickable = true
            wrap.setOnClickListener { showTab(index, false) }
            val llp = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
            )
            llp.weight = 1f
            bar.addView(wrap, llp)
        }
    }

    fun showTab(index: Int, force: Boolean) {
        tabIndex = index
        refreshTabBar()
        val host = content ?: return
        host.removeAllViews()
        val view: View = when (index) {
            1 -> accs.ensure()
            2 -> settings.ensure()
            else -> if (Prefs.section == "like") like.ensure() else home.ensure()
        }
        val params = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT
        )
        params.bottomMargin = dp(78f)
        host.addView(view, params)
        if (index == 1) { accs.refresh() }
        if (index == 2) settings.refreshPerms()
        if (index == 0 && Prefs.section == "like") {
            dispatchStatus(); dispatchLike(); like.onLogs(logLines)
            Api.get("/api/accounts") { code, o ->
                if (code == 200 && o != null) {
                    accounts = Api.arr(o, "accounts")
                    dispatchAccounts()
                }
            }
            return
        }
        if (index == 0) {
            dispatchStatus(); dispatchGen(); home.onLogs(logLines)
            Api.get("/api/accounts") { code, o ->
                if (code == 200 && o != null) {
                    accounts = Api.arr(o, "accounts")
                    dispatchAccounts()
                }
            }
        }
    }

    /** Header ke select-section se Craftland / Guild Glory switch. */
    fun switchSection(mode: String) {
        val want = when (mode) {
            "guild" -> "guild"
            "like" -> "like"
            else -> "craftland"
        }
        if (Prefs.section == want) return
        Prefs.section = want
        status = when (want) {
            "guild" -> guildStatus
            "like" -> likeStatus
            else -> craftlandStatus
        }
        accounts = JSONArray()
        gen = null
        home = HomeScreen(this)
        accs = AccountsScreen(this)
        like = LikeScreen(this)
        showTab(0, true)
        toast("Section: " + when (want) {
            "guild" -> "GUILD GLORY"
            "like" -> "LIKE BOTS"
            else -> "CRAFTLAND"
        }, true)
    }

    fun rebuildTheme(name: String) {
        themeName = name
        Prefs.theme = name
        p = Theme.palette(name)
        applyWindowTheme()
        home = HomeScreen(this)
        accs = AccountsScreen(this)
        like = LikeScreen(this)
        settings = SettingsScreen(this)
        buildShell()
        dispatchStatus()
        dispatchGen()
        dispatchAccounts()
    }

    fun cycleTheme() {
        val next = Theme.next(themeName)
        rebuildTheme(next)
        toast("Theme: " + Theme.label(next), true)
    }

    /* ---------------------------------------------------------------- splash */

    private fun buildSplash() {
        val r = root ?: return
        val s = FrameLayout(this)
        s.background = UI.backdrop(this, p)

        val col = LinearLayout(this)
        col.orientation = LinearLayout.VERTICAL
        col.gravity = Gravity.CENTER
        col.setPadding(dp(28f), dp(30f), dp(28f), dp(30f))

        val kicker = UI.text(this, "RUSHI MODS · v1.0", 9.5f, p.dim, true)
        kicker.letterSpacing = 0.22f
        col.addView(kicker)

        val mark = android.widget.ImageView(this)
        mark.setImageResource(R.drawable.rushi_logo)
        mark.scaleType = android.widget.ImageView.ScaleType.CENTER_CROP
        mark.background = UI.rounded(this, p.card, 26f, p.accent1, 1.5f)
        mark.clipToOutline = true
        val mlp = LinearLayout.LayoutParams(dp(118f), dp(118f))
        mlp.topMargin = dp(10f)
        col.addView(mark, mlp)

        col.addView(UI.gap(this, 14f))
        val logo = UI.text(this, "RUSHI MODS", 34f, p.text, true)
        logo.letterSpacing = 0.14f
        logo.gravity = Gravity.CENTER
        col.addView(logo)

        col.addView(UI.gap(this, 14f))
        val sub = UI.text(this, "VIP PREMIUM · CRAFTLAND BOTS", 10.5f, p.muted, true)
        sub.letterSpacing = 0.2f
        col.addView(sub)

        col.addView(UI.gap(this, 26f))
        val bar = LevelBar(this, p)
        bar.percent = 0.35f
        bar.layoutParams = LinearLayout.LayoutParams(dp(190f), dp(6f))
        col.addView(bar)

        val statusText = UI.text(this, "ENGINE BOOT HO RAHI HAI…", 11f, p.muted)
        statusText.gravity = Gravity.CENTER
        statusText.setPadding(0, dp(16f), 0, 0)
        col.addView(statusText)

        val err = UI.text(this, "", 10.5f, p.red)
        err.gravity = Gravity.CENTER
        err.setPadding(0, dp(12f), 0, 0)
        err.visibility = View.GONE
        col.addView(err)

        val retry = PillButton(this, p)
        retry.setLabel("Retry")
        retry.setGlyph(GlyphView.G.REFRESH)
        retry.visibility = View.GONE
        val rp = LinearLayout.LayoutParams(dp(160f), dp(48f))
        rp.topMargin = dp(18f)
        retry.layoutParams = rp
        retry.setOnClickListener {
            retry.visibility = View.GONE
            err.visibility = View.GONE
            statusText.text = "RETRY · ENGINE START…"
            bootEngine()
        }
        col.addView(retry)

        val wrap = FrameLayout(this)
        val lp = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        lp.gravity = Gravity.CENTER
        wrap.addView(col, lp)
        s.addView(wrap, FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT
        ))
        r.addView(s)

        splash = s
        splashStatus = statusText
        splashRetry = retry
        splashError = err

        handler.postDelayed({
            if (!booted) showBootError("Engine 50 second me start nahi hui")
        }, 50000)
    }

    private var splashRetry: PillButton? = null
    private var splashError: TextView? = null

    /* ------------------------------------------------------------------ boot */

    private fun bootEngine() {
        Engine.start(this, { msg ->
            runOnUiThread { splashStatus?.text = msg }
        }) { ok ->
            runOnUiThread {
                if (!ok) {
                    showBootError(Engine.lastError.ifBlank { "Python engine start nahi hui" })
                    return@runOnUiThread
                }
                splashStatus?.text = "LOGIN · SERVER SE CONNECT…"
                Api.auth { authed ->
                    if (authed) {
                        booted = true
                        startServices()
                        finishBoot()
                    } else {
                        showBootError("Login fail — local server ne token nahi diya")
                    }
                }
            }
        }
    }

    private fun showBootError(msg: String) {
        splashError?.text = msg.take(340)
        splashError?.visibility = View.VISIBLE
        splashRetry?.visibility = View.VISIBLE
        splashStatus?.text = "START NAHI HUA"
    }

    private fun finishBoot() {
        val r = root
        val s = splash
        if (r != null && s != null) {
            s.animate().alpha(0f).setDuration(240).withEndAction {
                try { r.removeView(s) } catch (e: Exception) { }
            }.start()
        }
        splash = null
        handler.post(pollStatus)
        handler.post(pollAccounts)
        handler.post(pollGen)
        handler.post(pollLogs)
        Api.get("/api/license") { code, o ->
            if (code == 200 && o != null) home.setVersion(Api.str(o, "version", "6.0"))
        }
    }

    private fun startServices() {
        try {
            startService(Intent(this, NexvoKeepAliveService::class.java))
        } catch (e: Exception) { }
    }

    /* -------------------------------------------------------------- dispatch */

    /* ══════════════════════════ LIKE BOTS actions ══════════════════════ */

    /** Like section ke apne accounts generate karo (jitne likes chahiye). */
    fun onLikeGenerate(count: Int) {
        val n = if (count <= 0) 10 else count
        Prefs.likeCount = n
        val body = JSONObject()
        body.put("count", n)
        body.put("region", Prefs.region)
        body.put("threads", if (n >= 400) 64 else if (n >= 100) 48 else 32)
        body.put("mode", "like")
        toast("Accounts generate ho rahe hain · " + Fmt.num(n), true)
        Api.postRaw("/api/generate-accounts", body) { code, o ->
            if (code / 100 == 2) {
                toast("Generator chalu · " + Fmt.num(n) + " accounts", true)
            } else {
                toast(Api.str(o, "message", "Generate fail"), false)
            }
        }
    }

    /** Target UID par likes bhejo (ek account = ek like). */
    fun onLikeStart(target: String, likes: Int) {
        val t = target.trim()
        if (t.isEmpty() || !t.all { it.isDigit() }) {
            toast("Target ka in-game UID daalo (sirf digits)", false)
            return
        }
        if (a_accounts() < likes && !Prefs.likeUseOthers) {
            toast("Accounts kam hain (" + Fmt.num(a_accounts()) + "/" + Fmt.num(likes) +
                ") · pehle Generate dabao", false)
            return
        }
        val body = JSONObject()
        body.put("target_uid", t)
        body.put("likes", likes)
        body.put("region", Prefs.region)
        body.put("mode", "like")
        body.put("include_others", Prefs.likeUseOthers)
        Prefs.likeTarget = t
        Prefs.likeCount = likes
        toast("Likes ja rahe hain · target " + t, true)
        Api.postRaw("/api/like/start", body) { code, o ->
            if (code / 100 == 2) {
                likeState = o?.optJSONObject("like")
                dispatchLike()
            } else {
                toast(Api.str(o, "message", "Like start fail"), false)
            }
        }
    }

    fun onLikeStop() {
        Api.postRaw("/api/like/stop", JSONObject()) { _, o ->
            likeState = o?.optJSONObject("like") ?: likeState
            dispatchLike()
            toast("Likes stop", true)
        }
    }

    private fun a_accounts(): Int = accounts.length()

    fun copyLikeLogs() {
        try {
            val cm = getSystemService(android.content.Context.CLIPBOARD_SERVICE)
                as android.content.ClipboardManager
            val store = logsOf("like")
            val text = if (store.isEmpty()) "Rushi Mods — Like logs khali hain"
            else store.joinToString("\n")
            cm.setPrimaryClip(android.content.ClipData.newPlainText("Rushi Mods like logs", text))
            toast("Like logs copy ho gaye (" + store.size + " lines)", true)
        } catch (e: Exception) {
            toast("Copy fail", false)
        }
    }

    fun clearLikeLogs() {
        clearLogsFor("like")
        like.onLogs(logsOf("like"))
        toast("Like logs clear", true)
    }

    fun dispatchLike() {
        val o = likeState ?: return
        if (tabIndex == 0 && Prefs.section == "like") like.onLike(o)
    }

    fun dispatchStatus() {
        val o = status ?: return
        if (tabIndex == 0) {
            if (Prefs.section == "like") like.onStatus(o) else home.onStatus(o)
        }
        if (tabIndex == 1) accs.onStatus(o)
        if (Floating.isShowing) Floating.update(this)
    }

    fun dispatchAccounts() {
        if (tabIndex == 1) accs.onAccounts(accounts)
        if (tabIndex == 0) {
            if (Prefs.section == "like") like.onAccounts(accounts)
            else home.onAccounts(accounts)
        }
    }

    fun dispatchGen() {
        val o = gen ?: return
        if (tabIndex == 0) home.onGen(o)
    }

    /* ----------------------------------------------------------------- utils */

    fun toast(msg: String, ok: Boolean = true) {
        UI.toast(toastHost, this, msg, p, ok)
    }

    fun showBanner(show: Boolean, msg: String) {
        val b = netBanner ?: return
        if (show) {
            b.text = msg
            b.visibility = View.VISIBLE
        } else {
            b.visibility = View.GONE
        }
    }

    fun requestOverlayPermission() {
        try {
            val i = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
            startActivity(i)
            toast("Overlay permission on karo, phir Floating Window dabao")
        } catch (e: Exception) {
            toast("Overlay settings khul nahi payi", false)
        }
    }

    fun hasOverlay(): Boolean = try {
        Settings.canDrawOverlays(this)
    } catch (e: Exception) {
        false
    }

    fun canNotify(): Boolean = try {
        if (Build.VERSION.SDK_INT >= 33) {
            checkSelfPermission("android.permission.POST_NOTIFICATIONS") == 0
        } else true
    } catch (e: Exception) { true }

    fun askNotify() {
        try {
            if (Build.VERSION.SDK_INT >= 33 && !canNotify()) {
                requestPermissions(arrayOf("android.permission.POST_NOTIFICATIONS"), 101)
            } else {
                toast("Notification permission already on hai")
            }
        } catch (e: Exception) { }
    }

    fun ignoringBattery(): Boolean = try {
        val pm = getSystemService(android.content.Context.POWER_SERVICE) as android.os.PowerManager
        pm.isIgnoringBatteryOptimizations(packageName)
    } catch (e: Exception) {
        false
    }

    fun askBattery() {
        try {
            startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
        } catch (e: Exception) {
            toast("Battery settings khul nahi payi", false)
        }
    }

    fun openUrl(url: String) {
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
        } catch (e: Exception) {
            toast("Link khul nahi paya", false)
        }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        accs.handleResult(requestCode, resultCode, data)
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        settings.refreshPerms()
    }

    override fun onResume() {
        super.onResume()
        if (booted) {
            settings.refreshPerms()
            if (status != null) dispatchStatus()
        }
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        if (Floating.isShowing) {
            try { Floating.hide(this) } catch (e: Exception) { }
        }
        super.onDestroy()
    }

    override fun onBackPressed() {
        if (tabIndex != 0) {
            showTab(0, false)
        } else {
            super.onBackPressed()
        }
    }
}
