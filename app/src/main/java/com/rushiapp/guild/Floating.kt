package com.rushiapp.guild

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.BitmapShader
import android.graphics.Canvas
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Shader
import android.os.Build
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject
import kotlin.math.min

/** Circular logo view used by the floating bubble and the app header. */
class CircleLogoView(c: Context) : View(c) {

    private var bmp: Bitmap? = BitmapFactory.decodeResource(c.resources, R.drawable.rushi_logo)
    private val art = Paint(Paint.ANTI_ALIAS_FLAG)
    private val ring = Paint(Paint.ANTI_ALIAS_FLAG)

    init {
        ring.style = Paint.Style.STROKE
    }

    fun setRingColor(color: Int) {
        ring.color = color
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val size = min(width, height).toFloat()
        if (size <= 0f) return
        val cx = width / 2f
        val cy = height / 2f
        val r = size / 2f
        val b = bmp
        if (b != null) {
            val shader = BitmapShader(b, Shader.TileMode.CLAMP, Shader.TileMode.CLAMP)
            val m = Matrix()
            val scale = Math.max(r * 2f / b.width, r * 2f / b.height)
            m.setScale(scale, scale)
            m.postTranslate(cx - b.width * scale / 2f, cy - b.height * scale / 2f)
            shader.setLocalMatrix(m)
            art.shader = shader
            canvas.drawCircle(cx, cy, r, art)
        }
        ring.strokeWidth = size * 0.06f
        canvas.drawCircle(cx, cy, r - ring.strokeWidth / 2f, ring)
    }
}

/**
 * Floating overlay: chhota circular RUSHI logo bubble. Tap karne par niche
 * panel khulta hai — online / offline bots, play time aur latest logs.
 */
object Floating {

    var isShowing = false
        private set

    private var container: FrameLayout? = null
    private var params: WindowManager.LayoutParams? = null
    private var bubble: FrameLayout? = null
    private var panel: LinearLayout? = null
    private var badge: TextView? = null
    private var logsTv: TextView? = null
    private var titleTv: TextView? = null
    private var craftOn: TextView? = null
    private var craftOff: TextView? = null
    private var craftTime: TextView? = null
    private var guildOn: TextView? = null
    private var guildGlory: TextView? = null
    private var guildMeta: TextView? = null
    private var guildSection: LinearLayout? = null
    private var expanded = false

    fun show(a: MainActivity) {
        if (isShowing) return
        try {
            val wm = a.getSystemService(Context.WINDOW_SERVICE) as WindowManager
            val p = a.p

            val root = FrameLayout(a)
            root.setPadding(a.dp(4f), a.dp(4f), a.dp(4f), a.dp(4f))

            /* ---------- circular bubble ---------- */
            val bubbleBox = FrameLayout(a)
            val size = a.dp(62f)
            val logo = CircleLogoView(a)
            logo.setRingColor(p.accent1)
            bubbleBox.addView(logo, FrameLayout.LayoutParams(size, size))
            bubbleBox.background = UI.rounded(a, android.graphics.Color.TRANSPARENT, 31f)
            bubbleBox.layoutParams = FrameLayout.LayoutParams(size, size)

            val badgeTv = TextView(a)
            badgeTv.textSize = 9f
            badgeTv.typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.BOLD)
            badgeTv.setTextColor(android.graphics.Color.WHITE)
            badgeTv.gravity = Gravity.CENTER
            badgeTv.background = UI.grad(a, p.green, UI.shade(p.green, 0.7f), 9f)
            badgeTv.setPadding(a.dp(4f), 0, a.dp(4f), 0)
            val blp = FrameLayout.LayoutParams(a.dp(24f), a.dp(18f))
            blp.gravity = Gravity.BOTTOM or Gravity.END
            bubbleBox.addView(badgeTv, blp)
            badge = badgeTv

            /* ---------- expandable panel ---------- */
            val panelBox = LinearLayout(a)
            panelBox.orientation = LinearLayout.VERTICAL
            panelBox.background = UI.rounded(a, UI.alpha(p.card, 0.98f), 20f, p.accent1, 1.5f)
            panelBox.setPadding(a.dp(14f), a.dp(12f), a.dp(14f), a.dp(12f))
            panelBox.visibility = View.GONE
            val plp = FrameLayout.LayoutParams(a.dp(238f), FrameLayout.LayoutParams.WRAP_CONTENT)
            panelBox.layoutParams = plp

            val head = LinearLayout(a)
            head.orientation = LinearLayout.HORIZONTAL
            head.gravity = Gravity.CENTER_VERTICAL
            val logoSmall = CircleLogoView(a)
            logoSmall.setRingColor(p.accent1)
            head.addView(logoSmall, LinearLayout.LayoutParams(a.dp(26f), a.dp(26f)))
            val tt = UI.text(a, "RUSHI MODS", 11.5f, p.text, true)
            tt.letterSpacing = 0.08f
            val tlp = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
            tlp.leftMargin = a.dp(8f)
            head.addView(tt, tlp)
            titleTv = tt
            val collapse = GlyphView(a)
            collapse.set(GlyphView.G.CLOSE, p.muted)
            collapse.layoutParams = LinearLayout.LayoutParams(a.dp(16f), a.dp(16f))
            collapse.isClickable = true
            collapse.setOnClickListener { setExpanded(a, false) }
            head.addView(collapse)
            panelBox.addView(head)

            panelBox.addView(UI.gap(a, 10f))

            /* ---------- SECTION 1: CRAFTLAND (upar) ---------- */
            val craftBox = LinearLayout(a)
            craftBox.orientation = LinearLayout.VERTICAL
            craftBox.background = UI.rounded(a, p.card2, 12f, p.stroke, 1f)
            craftBox.setPadding(a.dp(10f), a.dp(8f), a.dp(10f), a.dp(8f))
            craftBox.addView(UI.text(a, "CRAFTLAND", 9f, p.accent1, true))
            craftBox.addView(UI.gap(a, 6f))
            val cstats = LinearLayout(a)
            cstats.orientation = LinearLayout.HORIZONTAL
            val conBox = miniStat(a, "ONLINE", p.green)
            val coffBox = miniStat(a, "OFFLINE", p.red)
            craftOn = conBox.second
            craftOff = coffBox.second
            val clp1 = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
            clp1.rightMargin = a.dp(8f)
            cstats.addView(conBox.first, clp1)
            cstats.addView(coffBox.first, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
            craftBox.addView(cstats)
            craftBox.addView(UI.gap(a, 6f))
            val cTime = UI.text(a, "Playing: 00:00:00", 10f, p.muted, true)
            craftBox.addView(cTime)
            craftTime = cTime
            panelBox.addView(craftBox)

            /* ---------- SECTION 2: GUILD GLORY (niche) ---------- */
            panelBox.addView(UI.gap(a, 8f))
            val gBox = LinearLayout(a)
            gBox.orientation = LinearLayout.VERTICAL
            gBox.background = UI.rounded(a, p.card2, 12f, p.stroke, 1f)
            gBox.setPadding(a.dp(10f), a.dp(8f), a.dp(10f), a.dp(8f))
            gBox.addView(UI.text(a, "GUILD GLORY", 9f, p.accent2, true))
            gBox.addView(UI.gap(a, 6f))
            val gstats = LinearLayout(a)
            gstats.orientation = LinearLayout.HORIZONTAL
            val gonBox = miniStat(a, "ONLINE", p.green)
            val ggloryBox = miniStat(a, "GLORY", p.accent2)
            guildOn = gonBox.second
            guildGlory = ggloryBox.second
            val glp1 = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
            glp1.rightMargin = a.dp(8f)
            gstats.addView(gonBox.first, glp1)
            gstats.addView(ggloryBox.first, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
            gBox.addView(gstats)
            gBox.addView(UI.gap(a, 6f))
            val gMeta = UI.text(a, "Matches 0 · Groups 0", 10f, p.muted, true)
            gBox.addView(gMeta)
            guildMeta = gMeta
            gBox.visibility = View.GONE
            guildSection = gBox
            panelBox.addView(gBox)

            panelBox.addView(UI.gap(a, 8f))
            val logsTitle = UI.text(a, "LATEST LOGS", 9.5f, p.muted, true)
            logsTitle.letterSpacing = 0.1f
            panelBox.addView(logsTitle)
            panelBox.addView(UI.gap(a, 4f))
            val lt = TextView(a)
            lt.textSize = 9.5f
            lt.setTextColor(p.dim)
            lt.typeface = android.graphics.Typeface.create("monospace", android.graphics.Typeface.NORMAL)
            lt.maxLines = 4
            lt.setLineSpacing(a.dp(1f).toFloat(), 1f)
            lt.text = "…"
            logsTv = lt
            panelBox.addView(lt)

            panelBox.addView(UI.gap(a, 10f))
            val stop = LinearLayout(a)
            stop.orientation = LinearLayout.HORIZONTAL
            stop.gravity = Gravity.CENTER
            stop.background = UI.grad(a, p.red, UI.shade(p.red, 0.7f), 13f)
            stop.setPadding(a.dp(10f), a.dp(9f), a.dp(10f), a.dp(9f))
            val sg = GlyphView(a)
            sg.set(GlyphView.G.STOP, android.graphics.Color.WHITE)
            sg.layoutParams = LinearLayout.LayoutParams(a.dp(13f), a.dp(13f))
            stop.addView(sg)
            stop.addView(UI.text(a, " STOP ALL BOTS", 11f, android.graphics.Color.WHITE, true))
            stop.isClickable = true
            stop.setOnClickListener { v ->
                val act = a
                Api.postRaw("/api/stop?mode=craftland", JSONObject()) { code, o ->
                    UI.toast(act.window.decorView as android.view.ViewGroup, act,
                        if (o != null) Api.str(o, "message", "Stop bheja gaya") else "Stop fail", act.p, code / 100 == 2)
                }
                Api.postRaw("/api/stop?mode=guild", JSONObject()) { _, _ -> }
            }
            panelBox.addView(stop)

            root.addView(bubbleBox)
            root.addView(panelBox)
            bubble = bubbleBox
            panel = panelBox

            val wmParams = WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                overlayType(),
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
                PixelFormat.TRANSLUCENT
            )
            wmParams.gravity = Gravity.TOP or Gravity.START
            wmParams.x = a.dp(8f)
            wmParams.y = a.dp(120f)

            attachDrag(a, wm, bubbleBox, wmParams, true)
            attachDrag(a, wm, head, wmParams, false)

            wm.addView(root, wmParams)
            container = root
            params = wmParams
            isShowing = true
            expanded = false
            update(a)
        } catch (t: Throwable) {
            isShowing = false
        }
    }

    private fun miniStat(a: MainActivity, label: String, color: Int): Pair<View, TextView> {
        val p = a.p
        val box = LinearLayout(a)
        box.orientation = LinearLayout.VERTICAL
        box.background = UI.rounded(a, p.card2, 12f, p.stroke, 1f)
        box.setPadding(a.dp(10f), a.dp(8f), a.dp(10f), a.dp(8f))
        val l = UI.text(a, label, 8.5f, p.muted, true)
        l.letterSpacing = 0.08f
        box.addView(l)
        val v = UI.text(a, "0", 17f, color, true)
        box.addView(v)
        return box to v
    }

    private fun attachDrag(
        a: MainActivity,
        wm: WindowManager,
        target: View,
        wmParams: WindowManager.LayoutParams,
        tapToggles: Boolean
    ) {
        target.setOnTouchListener(object : View.OnTouchListener {
            private var dx = 0f
            private var dy = 0f
            private var downX = 0f
            private var downY = 0f
            private var moved = false
            private var downAt = 0L
            override fun onTouch(v: View, e: MotionEvent): Boolean {
                when (e.action) {
                    MotionEvent.ACTION_DOWN -> {
                        dx = e.rawX - wmParams.x
                        dy = e.rawY - wmParams.y
                        downX = e.rawX
                        downY = e.rawY
                        moved = false
                        downAt = System.currentTimeMillis()
                        return true
                    }
                    MotionEvent.ACTION_MOVE -> {
                        if (Math.abs(e.rawX - downX) > a.dp(6f) || Math.abs(e.rawY - downY) > a.dp(6f)) {
                            moved = true
                        }
                        if (moved) {
                            wmParams.x = (e.rawX - dx).toInt()
                            wmParams.y = (e.rawY - dy).toInt()
                            try { wm.updateViewLayout(container, wmParams) } catch (t: Throwable) { }
                        }
                        return true
                    }
                    MotionEvent.ACTION_UP -> {
                        val quick = System.currentTimeMillis() - downAt < 400
                        if (!moved && quick && tapToggles) {
                            setExpanded(a, !expanded)
                        }
                        return true
                    }
                }
                return false
            }
        })
    }

    private fun setExpanded(a: MainActivity, want: Boolean) {
        expanded = want
        bubble?.visibility = if (want) View.GONE else View.VISIBLE
        panel?.visibility = if (want) View.VISIBLE else View.GONE
        if (want) update(a)
    }

    @Suppress("DEPRECATION")
    private fun overlayType(): Int =
        if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        else WindowManager.LayoutParams.TYPE_PHONE

    fun hide(a: MainActivity) {
        val v = container
        if (v != null) {
            try {
                val wm = a.getSystemService(Context.WINDOW_SERVICE) as WindowManager
                wm.removeView(v)
            } catch (t: Throwable) { }
        }
        container = null
        params = null
        bubble = null
        panel = null
        isShowing = false
        expanded = false
    }

    private fun shot(s: String, n: Int): String {
        var t = s.replace("\n", " ").replace("\r", " ").trim()
        if (t.length > n) t = t.take(n) + "…"
        return t
    }

    private var lastRender = 0L

    fun update(a: MainActivity) {
        if (!isShowing) return
        render(a, a.craftlandStatus, a.guildStatus)
        val now = System.currentTimeMillis()
        if (now - lastRender < 900) return
        lastRender = now
        /* Floating window khud dono sections ka status refresh karta hai — agar
           user dusre section me hai tab bhi panel live rahe. */
        Api.getRaw("/api/status?mode=craftland") { code, o ->
            if (code == 200 && o != null) {
                a.craftlandStatus = o
                render(a, a.craftlandStatus, a.guildStatus)
            }
        }
        Api.getRaw("/api/status?mode=guild") { code, o ->
            if (code == 200 && o != null) {
                a.guildStatus = o
                render(a, a.craftlandStatus, a.guildStatus)
            }
        }
    }

    /** Ek panel me dono sections: upar Craftland, niche Guild Glory. */
    private fun render(a: MainActivity, craft: JSONObject?, guild: JSONObject?) {
        val p = a.p
        val cr = craft?.optBoolean("running", false) ?: false
        val gr = guild?.optBoolean("running", false) ?: false

        val cCounts = craft?.optJSONObject("id_counts")
        val con = (cCounts?.optInt("available", 0) ?: 0) + (cCounts?.optInt("in_match", 0) ?: 0)
        val cTotal = craft?.optInt("account_count", a.accounts.length()) ?: a.accounts.length()
        val coff = Math.max(0, cTotal - con)

        val g = guild?.optJSONObject("guild")
        val gAlive = g?.optInt("alive", 0) ?: 0
        val gCounts = guild?.optJSONObject("id_counts")
        val gon = if (gAlive > 0) gAlive else
            ((gCounts?.optInt("available", 0) ?: 0) + (gCounts?.optInt("in_match", 0) ?: 0) +
                (gCounts?.optInt("online", 0) ?: 0) + (gCounts?.optInt("team", 0) ?: 0))

        badge?.text = if (con + gon > 999) "999+" else (con + gon).toString()
        badge?.background = if (cr || gr)
            UI.grad(a, p.green, UI.shade(p.green, 0.7f), 9f)
        else UI.rounded(a, p.dim, 9f)
        titleTv?.text = when {
            cr && gr -> "RUSHI MODS · BOTH LIVE"
            cr -> "RUSHI MODS · CRAFTLAND"
            gr -> "RUSHI MODS · GUILD GLORY"
            else -> "RUSHI MODS"
        }

        craftOn?.text = Fmt.num(con)
        craftOff?.text = Fmt.num(coff)
        craftTime?.text = "Playing: " + Fmt.clock(if (cr) craft?.optInt("elapsed", 0) ?: 0 else 0) +
            (if (cr) "" else "  ·  idle")

        guildSection?.visibility = if (gr) View.VISIBLE else View.GONE
        if (gr) {
            guildOn?.text = Fmt.num(gon)
            guildGlory?.text = Fmt.num(g?.optInt("total_glory", 0) ?: 0)
            guildMeta?.text = "Matches " + Fmt.num(g?.optInt("matches_done", 0) ?: 0) +
                " · Groups " + Fmt.num(g?.optInt("groups", 0) ?: 0) +
                " · " + Fmt.clock(guild?.optInt("elapsed", 0) ?: 0)
        }

        val lines = if (gr && !cr) a.logsOf("guild") else a.logLines
        if (logsTv != null) {
            if (lines.isEmpty()) {
                logsTv?.text = "Abhi koi log nahi"
            } else {
                val sb = StringBuilder()
                val from = Math.max(0, lines.size - 4)
                for (i in from until lines.size) {
                    if (sb.isNotEmpty()) sb.append("\n")
                    sb.append(shot(lines[i], 64))
                }
                logsTv?.text = sb.toString()
            }
        }
    }

}
