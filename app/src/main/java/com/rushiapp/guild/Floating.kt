package com.rushiapp.guild

import android.content.Context
import android.graphics.Color
import android.graphics.PixelFormat
import android.os.Build
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject

/** Small always-on-top status window (native overlay, no WebView). */
object Floating {

    var isShowing = false
        private set

    private var view: View? = null
    private var params: WindowManager.LayoutParams? = null
    private var online: TextView? = null
    private var total: TextView? = null
    private var status: TextView? = null

    fun show(a: MainActivity) {
        if (isShowing) return
        try {
            val wm = a.getSystemService(Context.WINDOW_SERVICE) as WindowManager
            val p = a.p

            val card = LinearLayout(a)
            card.orientation = LinearLayout.VERTICAL
            card.background = UI.rounded(a, UI.alpha(p.card, 0.98f), 18f, p.accent1, 1.5f)
            card.setPadding(a.dp(14f), a.dp(12f), a.dp(14f), a.dp(12f))

            val head = LinearLayout(a)
            head.orientation = LinearLayout.HORIZONTAL
            head.gravity = Gravity.CENTER_VERTICAL
            val title = UI.text(a, "NEXVO", 11f, p.accent2, true)
            title.letterSpacing = 0.12f
            head.addView(title, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
            val close = GlyphView(a)
            close.set(GlyphView.G.CLOSE, p.muted)
            val cs = a.dp(16f)
            close.layoutParams = LinearLayout.LayoutParams(cs, cs)
            close.isClickable = true
            close.setOnClickListener { hide(a) }
            head.addView(close)
            card.addView(head)

            status = UI.text(a, "IDLE", 10f, p.muted, true)
            card.addView(status)

            card.addView(UI.gap(a, 6f))
            val row = LinearLayout(a)
            row.orientation = LinearLayout.HORIZONTAL
            online = UI.text(a, "0", 17f, p.green, true)
            val onLbl = UI.text(a, " online", 9.5f, p.muted)
            total = UI.text(a, "0", 17f, p.text, true)
            val totLbl = UI.text(a, " total", 9.5f, p.muted)
            row.addView(online)
            row.addView(onLbl)
            row.addView(UI.hgap(a, 10f))
            row.addView(total)
            row.addView(totLbl)
            card.addView(row)

            card.addView(UI.gap(a, 10f))
            val stop = LinearLayout(a)
            stop.orientation = LinearLayout.HORIZONTAL
            stop.gravity = Gravity.CENTER
            stop.background = UI.rounded(a, UI.alpha(p.red, 0.18f), 12f, UI.alpha(p.red, 0.5f), 1f)
            stop.setPadding(a.dp(10f), a.dp(8f), a.dp(10f), a.dp(8f))
            val sg = GlyphView(a)
            sg.set(GlyphView.G.STOP, p.red)
            val sgs = a.dp(13f)
            sg.layoutParams = LinearLayout.LayoutParams(sgs, sgs)
            stop.addView(sg)
            val st = UI.text(a, " Stop All", 11f, p.red, true)
            stop.addView(st)
            stop.isClickable = true
            stop.setOnClickListener {
                Api.post("/api/stop", JSONObject()) { _, o ->
                    UI.toast(a.window.decorView as android.view.ViewGroup, a, "Stop bheja gaya", p, true)
                }
            }
            card.addView(stop)

            val wmParams = WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                overlayType(),
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                    WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                PixelFormat.TRANSLUCENT
            )
            wmParams.gravity = Gravity.TOP or Gravity.START
            wmParams.x = a.dp(12f)
            wmParams.y = a.dp(80f)

            card.setOnTouchListener(object : View.OnTouchListener {
                private var dx = 0f
                private var dy = 0f
                private var moved = false
                override fun onTouch(v: View, e: MotionEvent): Boolean {
                    when (e.action) {
                        MotionEvent.ACTION_DOWN -> {
                            dx = e.rawX - wmParams.x
                            dy = e.rawY - wmParams.y
                            moved = false
                        }
                        MotionEvent.ACTION_MOVE -> {
                            wmParams.x = (e.rawX - dx).toInt()
                            wmParams.y = (e.rawY - dy).toInt()
                            moved = true
                            try { wm.updateViewLayout(v, wmParams) } catch (t: Throwable) { }
                        }
                    }
                    return moved
                }
            })

            wm.addView(card, wmParams)
            view = card
            params = wmParams
            isShowing = true
            update(a)
        } catch (t: Throwable) {
            isShowing = false
        }
    }

    @Suppress("DEPRECATION")
    private fun overlayType(): Int =
        if (Build.VERSION.SDK_INT >= 26) WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        else WindowManager.LayoutParams.TYPE_PHONE

    fun hide() {
        val a = currentActivity
        if (a != null) hide(a)
    }

    private var currentActivity: MainActivity? = null

    fun hide(a: MainActivity) {
        val v = view
        if (v != null) {
            try {
                val wm = a.getSystemService(Context.WINDOW_SERVICE) as WindowManager
                wm.removeView(v)
            } catch (t: Throwable) { }
        }
        view = null
        params = null
        isShowing = false
    }

    fun update(a: MainActivity) {
        currentActivity = a
        val v = view ?: return
        if (!isShowing) return
        val p = a.p
        val st = a.status
        val running = st?.optBoolean("running", false) ?: false
        val counts = st?.optJSONObject("id_counts")
        val on = (counts?.optInt("available", 0) ?: 0) + (counts?.optInt("in_match", 0) ?: 0)
        val totalN = st?.optInt("account_count", a.accounts.length()) ?: a.accounts.length()
        online?.text = Fmt.num(on)
        total?.text = Fmt.num(totalN)
        status?.text = if (running) "RUNNING" else "IDLE"
        status?.setTextColor(if (running) p.green else p.muted)
        online?.setTextColor(p.green)
    }
}
