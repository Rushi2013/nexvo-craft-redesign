package com.rushiapp.guild

import android.graphics.Typeface
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.TextView

class SettingsScreen(a: MainActivity) : Screen(a) {

    private val swatches = ArrayList<LinearLayout>()
    private var overlayBtn: TextView? = null
    private var notifyBtn: TextView? = null
    private var batteryBtn: TextView? = null
    private var storageBtn: TextView? = null
    private var permCount: TextView? = null
    private var floatRow: TextView? = null

    override fun build(): View {
        val c = a
        val scroll = UI.scroll(c)
        val body = UI.pageBody(c, p)
        scroll.addView(body)

        body.addView(UI.text(c, "Settings", 22f, p.text, true))
        body.addView(UI.text(c, "Theme, permissions aur app info", 11f, p.muted))
        body.addView(UI.gap(c, 12f))
        body.addView(UI.sectionBar(c, p, Prefs.section) { mode -> a.switchSection(mode) })
        body.addView(UI.gap(c, 14f))

        /* theme card */
        val theme = UI.card(c, p)
        theme.addView(UI.title(c, "App Theme", p))
        theme.addView(UI.text(c, "Poora app turant naye colours me badal jayega", 11f, p.muted))
        theme.addView(UI.gap(c, 12f))
        val row = UI.row(c)
        for (name in Theme.names) {
            val item = themeSwatch(name)
            val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            lp.rightMargin = c.dp(8f)
            row.addView(item, lp)
            swatches.add(item)
        }
        theme.addView(row)
        body.addView(theme)

        /* permissions */
        val perms = UI.card(c, p)
        val ph = UI.row(c)
        ph.addView(UI.title(c, "Permissions", p),
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        permCount = UI.pill(c, "0 / 4", p.muted, p.chip)
        ph.addView(permCount)
        perms.addView(ph)
        perms.addView(UI.gap(c, 12f))
        overlayBtn = permRow(perms, "Display over other apps", "Floating window ke liye", GlyphView.G.SHIELD) {
            a.requestOverlayPermission()
        }
        notifyBtn = permRow(perms, "Notifications", "Service chalti rahe", GlyphView.G.BELL) {
            a.askNotify()
        }
        batteryBtn = permRow(perms, "Battery optimization", "Background me band na ho", GlyphView.G.BOLT) {
            a.askBattery()
        }
        storageBtn = permRow(perms, "Storage / Downloads", "Export JSON save karne ke liye", GlyphView.G.DOWNLOAD) {
            a.toast("Export Download folder me save hota hai")
        }
        body.addView(perms)

        /* tools */
        val tools = UI.card(c, p)
        tools.addView(UI.title(c, "Account Tools", p))
        tools.addView(UI.gap(c, 10f))

        val reset = toolRow("Delete all accounts", p.red, GlyphView.G.TRASH) { confirmWipe() }
        tools.addView(reset)
        tools.addView(UI.gap(c, 8f))
        val purge = toolRow("Purge banned accounts", p.orange, GlyphView.G.SHIELD) {
            Api.post("/api/purge-banned", org.json.JSONObject()) { code, o ->
                a.toast(if (o != null) Api.str(o, "message", "Done") else "Fail", code / 100 == 2)
                a.accs.refresh()
            }
        }
        tools.addView(purge)
        tools.addView(UI.gap(c, 8f))
        val scan = toolRow("Blacklist scan", p.accent2, GlyphView.G.SEARCH) {
            Api.post("/api/blacklist-scan", org.json.JSONObject()) { code, o ->
                a.toast(if (o != null) Api.str(o, "message", "Scan start") else "Scan fail", code / 100 == 2)
            }
        }
        tools.addView(scan)
        body.addView(tools)

        /* about */
        val about = UI.card(c, p)
        about.addView(UI.title(c, "About", p))
        about.addView(UI.gap(c, 10f))
        about.addView(infoRow("Version", "1.0 · native Kotlin"))
        about.addView(infoRow("Package", "com.rushiapp.guild"))
        about.addView(infoRow("Engine", "Embedded Python · CraftLand bots"))
        about.addView(UI.gap(c, 12f))
        val ig = UI.row(c)
        ig.background = UI.rounded(c, p.card2, 14f, p.stroke, 1f)
        ig.setPadding(c.dp(12f), c.dp(12f), c.dp(12f), c.dp(12f))
        ig.isClickable = true
        ig.setOnClickListener { a.openUrl("https://instagram.com/rushikeshsapkal_96k") }
        val g = GlyphView(c)
        g.set(GlyphView.G.INFO, p.accent2)
        val gs = c.dp(18f)
        g.layoutParams = LinearLayout.LayoutParams(gs, gs)
        ig.addView(g)
        val igT = UI.text(c, "@rushikeshsapkal_96k", 12.5f, p.text, true)
        val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        lp.leftMargin = c.dp(10f)
        ig.addView(igT, lp)
        val chev = GlyphView(c)
        chev.set(GlyphView.G.CHEVRON, p.dim)
        chev.layoutParams = LinearLayout.LayoutParams(gs, gs)
        ig.addView(chev)
        about.addView(ig)
        body.addView(about)

        val foot = UI.text(c, "RUSHI MODS v1.0 · made for CraftLand", 10f, p.dim)
        foot.gravity = Gravity.CENTER
        body.addView(foot)

        floatRow = null
        refreshPerms()
        return scroll
    }

    private fun themeSwatch(name: String): LinearLayout {
        val c = a
        val palette = Theme.palette(name)
        val box = LinearLayout(c)
        box.orientation = LinearLayout.VERTICAL
        box.gravity = Gravity.CENTER
        box.setPadding(c.dp(6f), c.dp(10f), c.dp(6f), c.dp(10f))
        box.isClickable = true
        box.setOnClickListener {
            a.rebuildTheme(name)
            a.toast("Theme: " + Theme.label(name))
        }
        val dot = View(c)
        dot.background = UI.grad(c, palette.bgTop, palette.accent1, 14f)
        val dlp = LinearLayout.LayoutParams(c.dp(38f), c.dp(38f))
        dlp.gravity = Gravity.CENTER
        box.addView(dot, dlp)
        box.addView(UI.gap(c, 6f))
        val t = UI.text(c, Theme.label(name), 10.5f, p.muted, true)
        t.gravity = Gravity.CENTER
        box.addView(t)
        box.tag = name
        paintSwatch(box, name)
        return box
    }

    private fun paintSwatch(box: LinearLayout, name: String) {
        val on = Prefs.theme == name
        box.background = if (on)
            UI.rounded(a, UI.alpha(p.accent1, 0.16f), 14f, p.accent1, 1.5f)
        else UI.rounded(a, p.card2, 14f, p.stroke, 1f)
    }

    private fun permRow(
        parent: LinearLayout,
        title: String,
        sub: String,
        g: GlyphView.G,
        onClick: () -> Unit
    ): TextView {
        val c = a
        val row = UI.row(c)
        row.setPadding(0, c.dp(6f), 0, c.dp(6f))
        val icon = UI.iconCircle(c, g, p.muted, p.chip, 34)
        row.addView(icon)
        val col = UI.column(c)
        col.addView(UI.text(c, title, 12.5f, p.text, true))
        col.addView(UI.text(c, sub, 10.5f, p.dim))
        val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        lp.leftMargin = c.dp(10f)
        row.addView(col, lp)
        val btn = UI.pill(c, "Allow", p.accent1, UI.alpha(p.accent1, 0.14f))
        btn.isClickable = true
        btn.setOnClickListener { onClick() }
        row.addView(btn)
        row.isClickable = true
        parent.addView(row)
        return btn
    }

    fun refreshPerms() {
        val overlay = a.hasOverlay()
        val notif = a.canNotify()
        val battery = a.ignoringBattery()
        setAllow(overlayBtn, overlay)
        setAllow(notifyBtn, notif)
        setAllow(batteryBtn, battery)
        setAllow(storageBtn, true)
        val done = (if (overlay) 1 else 0) + (if (notif) 1 else 0) + (if (battery) 1 else 0) + 1
        permCount?.text = "$done / 4"
        for (box in swatches) paintSwatch(box, box.tag as String)
    }

    private fun setAllow(btn: TextView?, ok: Boolean) {
        if (btn == null) return
        btn.text = if (ok) "Allowed" else "Allow"
        btn.setTextColor(if (ok) p.green else p.accent1)
        btn.background = UI.rounded(
            a, UI.alpha(if (ok) p.green else p.accent1, 0.14f), 9f,
            UI.alpha(if (ok) p.green else p.accent1, 0.45f), 1f
        )
    }

    private fun toolRow(title: String, color: Int, g: GlyphView.G, onClick: () -> Unit): LinearLayout {
        val c = a
        val row = UI.row(c)
        row.background = UI.rounded(c, p.card2, 14f, p.stroke, 1f)
        row.setPadding(c.dp(12f), c.dp(12f), c.dp(12f), c.dp(12f))
        row.isClickable = true
        row.setOnClickListener { onClick() }
        val icon = GlyphView(c)
        icon.set(g, color)
        val gs = c.dp(17f)
        icon.layoutParams = LinearLayout.LayoutParams(gs, gs)
        row.addView(icon)
        val t = UI.text(c, title, 12.5f, p.text, true)
        val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        lp.leftMargin = c.dp(10f)
        row.addView(t, lp)
        val chev = GlyphView(c)
        chev.set(GlyphView.G.CHEVRON, p.dim)
        chev.layoutParams = LinearLayout.LayoutParams(gs, gs)
        row.addView(chev)
        return row
    }

    private fun infoRow(label: String, value: String): LinearLayout {
        val c = a
        val row = UI.row(c)
        row.setPadding(0, c.dp(5f), 0, c.dp(5f))
        row.addView(UI.text(c, label, 11.5f, p.muted),
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        row.addView(UI.text(c, value, 11.5f, p.text, true))
        return row
    }

    private fun confirmWipe() {
        android.app.AlertDialog.Builder(a)
            .setTitle("Sab accounts delete?")
            .setMessage("Ye sabhi accounts pool se hata dega. Undo nahi hoga.")
            .setPositiveButton("Delete All") { _, _ ->
                Api.post("/api/delete-all", org.json.JSONObject()) { code, o ->
                    a.toast(if (o != null) Api.str(o, "message", "Deleted") else "Fail", code / 100 == 2)
                    a.accs.refresh()
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }
}
