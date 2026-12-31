package com.rushiapp.guild

import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject

/**
 * LIKE BOTS — Free Fire profile par real likes bhejne ka section.
 *
 * Flow (user ke liye):
 *   1. Target ka **in-game UID** daalo (jaise 8804331104).
 *   2. Kitne likes chahiye chuno — 10 ke multiples me (10/20/50/100 …),
 *      ya khud number type karo (400, 500 …).
 *   3. "Generate Accounts" — itne hi accounts ban jaate hain (Like section
 *      ke apne accounts, Craftland/Guild se bilkul alag).
 *   4. "Send Likes" — har account us profile par ek like bhejta hai.
 *
 * Ek account = ek like (Free Fire ka niyam). Is liye 25 likes ke liye
 * 25 accounts chahiye — app khud mana kar dega agar accounts kam hain.
 */
class LikeScreen(a: MainActivity) : Screen(a) {

    private var targetInput: EditText? = null
    private var countInput: EditText? = null
    private var accountsLabel: TextView? = null
    private var progressLabel: TextView? = null
    private var statusPill: TextView? = null
    private var logView: TextView? = null
    private val logLines = ArrayList<String>()

    private val presets = listOf(10, 20, 30, 50, 100, 200, 500)
    private var picked = 0

    override fun build(): View {
        val c = a
        val scroll = UI.scroll(c)
        val body = UI.pageBody(c, p)

        body.addView(header())
        body.addView(UI.gap(c, 12f))
        body.addView(UI.sectionBar(c, p, Prefs.section) { mode -> a.switchSection(mode) })

        /* ---------- target UID ---------- */
        val tCard = UI.card(c, p)
        tCard.addView(UI.label(c, "TARGET IN-GAME UID", p))
        tCard.addView(UI.gap(c, 6f))
        val ti = UI.input(c, p, "jaise 8804331104", Prefs.likeTarget)
        ti.inputType = InputType.TYPE_CLASS_NUMBER
        targetInput = ti
        tCard.addView(ti)
        tCard.addView(UI.gap(c, 6f))
        tCard.addView(UI.text(c,
            "Wo UID jiske profile par likes bhejne hain (game me profile → UID).",
            10.5f, p.muted))
        body.addView(tCard)
        body.addView(UI.gap(c, 12f))

        /* ---------- likes count ---------- */
        val cCard = UI.card(c, p)
        cCard.addView(UI.label(c, "KITNE LIKES CHAHIYE", p))
        cCard.addView(UI.gap(c, 8f))
        val chips = LinearLayout(c)
        chips.orientation = LinearLayout.HORIZONTAL
        chips.gravity = Gravity.CENTER_VERTICAL
        val chipRow = LinearLayout(c)
        chipRow.orientation = LinearLayout.HORIZONTAL
        var first = true
        for (n in presets) {
            val b = chip(n.toString()) { applyCount(n) }
            val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            if (!first) lp.marginStart = c.dp(5f)
            first = false
            chipRow.addView(b, lp)
        }
        chips.addView(chipRow)
        cCard.addView(chips)
        cCard.addView(UI.gap(c, 8f))

        val ci = UI.input(c, p, "ya khud number daalo (10 ke multiples)",
            if (Prefs.likeCount > 0) Prefs.likeCount.toString() else "10")
        ci.inputType = InputType.TYPE_CLASS_NUMBER
        countInput = ci
        cCard.addView(ci)
        cCard.addView(UI.gap(c, 6f))
        accountsLabel = UI.text(c, "Accounts: —", 11f, p.text, true)
        cCard.addView(accountsLabel)
        cCard.addView(UI.gap(c, 10f))

        val genBtn = PillButton(c, p)
        genBtn.setLabel("Generate Accounts")
        genBtn.setGlyph(GlyphView.G.BOLT)
        genBtn.setOnClickListener { a.onLikeGenerate(readCount()) }
        cCard.addView(genBtn, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(48f)))
        body.addView(cCard)
        body.addView(UI.gap(c, 12f))

        /* ---------- send likes ---------- */
        val sCard = UI.card(c, p)
        statusPill = UI.pill(c, "IDLE", p.muted, p.chip)
        sCard.addView(statusPill)
        sCard.addView(UI.gap(c, 8f))
        progressLabel = UI.text(c, "Likes: 0 / 0 · fail 0", 13f, p.text, true)
        sCard.addView(progressLabel)
        sCard.addView(UI.gap(c, 10f))

        val row = UI.row(c)
        val start = PillButton(c, p)
        start.setLabel("Send Likes")
        start.setGlyph(GlyphView.G.BOLT)
        start.setOnClickListener { a.onLikeStart(readTarget(), readCount()) }
        val stop = PillButton(c, p)
        stop.setLabel("Stop")
        stop.setGlyph(GlyphView.G.STOP)
        stop.setOnClickListener { a.onLikeStop() }
        val lp1 = LinearLayout.LayoutParams(0, c.dp(48f), 1f)
        val lp2 = LinearLayout.LayoutParams(0, c.dp(48f), 1f)
        lp2.marginStart = c.dp(8f)
        row.addView(start, lp1)
        row.addView(stop, lp2)
        sCard.addView(row)
        sCard.addView(UI.gap(c, 6f))
        sCard.addView(UI.text(c,
            "Ek account = ek like. Accounts kam hain to app pehle jeetne " +
            "accounts banane bolta hai (10 ke multiples).", 10.5f, p.muted))
        body.addView(sCard)
        body.addView(UI.gap(c, 12f))

        /* ---------- verification / pool ---------- */
        val vCard = UI.card(c, p)
        vCard.addView(UI.text(c, "LIKES VERIFY", 9.5f, p.muted, true))
        vCard.addView(UI.gap(c, 8f))
        val toggle = UI.row(c)
        val tg = PillButton(c, p)
        tg.setLabel(if (Prefs.likeUseOthers) "Progress Accounts: ON" else "Progress Accounts: OFF")
        tg.setGlyph(if (Prefs.likeUseOthers) GlyphView.G.CHECK else GlyphView.G.STOP)
        tg.setOnClickListener {
            Prefs.likeUseOthers = !Prefs.likeUseOthers
            tg.setLabel(if (Prefs.likeUseOthers) "Progress Accounts: ON" else "Progress Accounts: OFF")
            tg.setGlyph(if (Prefs.likeUseOthers) GlyphView.G.CHECK else GlyphView.G.STOP)
        }
        toggle.addView(tg, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(44f)))
        vCard.addView(toggle)
        vCard.addView(UI.gap(c, 6f))
        vCard.addView(UI.text(c,
            "ON rakho to Craftland/Guild pool ke purane (progress wale) accounts bhi " +
            "likes bhejenge — inhi accounts ke paas like quota hota hai. " +
            "Run ke baad log me asli counter dikhega: 2722 → 2732 (+10).",
            10.5f, p.muted))
        body.addView(vCard)
        body.addView(UI.gap(c, 12f))

        /* ---------- logs (is section ke apne) ---------- */
        val lCard = UI.card(c, p)
        val lHead = UI.row(c)
        lHead.addView(UI.label(c, "LIKE LOGS", p))
        val spacer = View(c)
        lHead.addView(spacer, LinearLayout.LayoutParams(0, 1, 1f))
        val copy = chip("Copy") { a.copyLikeLogs() }
        val clr = chip("Clear") { a.clearLikeLogs() }
        lHead.addView(copy)
        val lp3 = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        lp3.marginStart = c.dp(6f)
        lHead.addView(clr, lp3)
        lCard.addView(lHead)
        lCard.addView(UI.gap(c, 8f))
        val lv = UI.text(c, "Abhi koi log nahi…", 10.5f, p.muted)
        lv.setTextIsSelectable(true)
        logView = lv
        lCard.addView(lv)
        body.addView(lCard)

        scroll.addView(body)
        return scroll
    }

    /* ------------------------------------------------------------------ ui */

    private fun header(): View {
        val c = a
        val card = UI.card(c, p)
        val row = UI.row(c)
        val g = GlyphView(c)
        g.set(GlyphView.G.BOLT, p.accent2)
        val gs = c.dp(26f)
        g.layoutParams = LinearLayout.LayoutParams(gs, gs)
        row.addView(g)
        val col = UI.column(c)
        val t = UI.text(c, "LIKE BOTS", 18f, p.text, true)
        col.addView(t)
        col.addView(UI.text(c, "Free Fire profile likes · apne accounts",
            10.5f, p.muted))
        val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        lp.marginStart = c.dp(10f)
        row.addView(col, lp)
        card.addView(row)
        return card
    }

    private fun chip(label: String, onClick: () -> Unit): TextView {
        val c = a
        val v = UI.pill(c, label, p.text, p.chip)
        v.isClickable = true
        v.setPadding(c.dp(10f), c.dp(6f), c.dp(10f), c.dp(6f))
        v.setOnClickListener { onClick() }
        return v
    }

    private fun applyCount(n: Int) {
        picked = n
        Prefs.likeCount = n
        countInput?.setText(n.toString())
    }

    private fun readCount(): Int {
        val raw = countInput?.text?.toString()?.trim() ?: ""
        val n = raw.toIntOrNull() ?: Prefs.likeCount
        val fixed = if (n <= 0) 10 else n
        Prefs.likeCount = fixed
        return fixed
    }

    private fun readTarget(): String {
        val t = targetInput?.text?.toString()?.trim() ?: ""
        if (t.isNotEmpty()) Prefs.likeTarget = t
        return t
    }

    fun refresh() {
        targetInput?.setText(Prefs.likeTarget)
        accountsLabel?.text = "Accounts: " + Fmt.num(a.accounts.length())
    }

    /* ------------------------------------------------------------- updates */

    override fun onStatus(o: JSONObject) {
        accountsLabel?.text = "Accounts: " + Fmt.num(a.accounts.length())
    }

    override fun onAccounts(arr: JSONArray) {
        accountsLabel?.text = "Accounts: " + Fmt.num(arr.length())
    }

    override fun onGen(o: JSONObject) {
        val done = o.optInt("done", 0)
        val req = o.optInt("requested", 0)
        if (req > 0) {
            progressLabel?.text = "Generate ho rahe hain · " +
                Fmt.num(done) + " / " + Fmt.num(req)
        }
    }

    fun onLike(o: JSONObject) {
        val ok = o.optInt("ok", 0)
        val req = o.optInt("requested", 0)
        val fail = o.optInt("fail", 0)
        val running = o.optBoolean("running", false)
        val accs = o.optInt("accounts", 0)
        val need = o.optInt("need_accounts", 0)
        val target = o.optString("target_uid", "")
        if (target.isNotEmpty()) Prefs.likeTarget = target
        val before = if (o.has("likes_before") && !o.isNull("likes_before")) o.optInt("likes_before") else -1
        val after = if (o.has("likes_after") && !o.isNull("likes_after")) o.optInt("likes_after") else -1
        val verified = o.optInt("verified", 0)
        val counter = if (before >= 0 && after >= 0) " · profile " + Fmt.num(before) + "→" + Fmt.num(after)
        else ""
        val ver = if (verified > 0) " · VERIFIED +" + Fmt.num(verified) else ""
        progressLabel?.text = "Likes: " + Fmt.num(ok) + " / " + Fmt.num(req) +
            " · fail " + Fmt.num(fail) + counter + ver +
            (if (need > 0) " · " + Fmt.num(need) + " accounts aur chahiye" else "")
        accountsLabel?.text = "Accounts: " + Fmt.num(accs)
        statusPill?.let {
            it.text = if (running) "RUNNING" else "IDLE"
            it.setTextColor(if (running) p.onAccent else p.muted)
            it.background = if (running) UI.grad(a, p.accent1, p.accent2, 12f)
            else UI.rounded(a, p.chip, 12f, p.stroke, 1f)
        }
    }

    fun onLogs(lines: List<String>) {
        logLines.clear()
        logLines.addAll(lines)
        val lv = logView ?: return
        lv.text = if (logLines.isEmpty()) "Abhi koi log nahi…"
        else logLines.takeLast(60).joinToString("\n")
    }

    fun logsText(): String = logLines.joinToString("\n")
}
