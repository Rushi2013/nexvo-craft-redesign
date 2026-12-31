package com.rushiapp.guild

import android.app.Dialog
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.Window
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

fun Context.dp(v: Float): Int = (v * resources.displayMetrics.density).toInt()

object UI {

    fun rounded(
        c: Context, color: Int, radiusDp: Float, stroke: Int = 0, strokeDp: Float = 1f
    ): GradientDrawable {
        val d = GradientDrawable()
        d.shape = GradientDrawable.RECTANGLE
        d.cornerRadius = (radiusDp * c.resources.displayMetrics.density)
        d.setColor(color)
        if (stroke != 0) d.setStroke(c.dp(strokeDp).coerceAtLeast(1), stroke)
        return d
    }

    fun grad(c: Context, c1: Int, c2: Int, radiusDp: Float): GradientDrawable {
        val d = GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT, intArrayOf(c1, c2))
        d.cornerRadius = (radiusDp * c.resources.displayMetrics.density)
        return d
    }

    fun backdrop(c: Context, p: Palette): GradientDrawable =
        GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, intArrayOf(p.bgTop, p.bgBottom))

    fun text(c: Context, s: String, sp: Float, color: Int, bold: Boolean = false): TextView {
        val t = TextView(c)
        t.text = s
        t.setTextColor(color)
        t.textSize = sp
        t.typeface = if (bold) Typeface.create("sans-serif-medium", Typeface.BOLD)
        else Typeface.create("sans-serif", Typeface.NORMAL)
        t.includeFontPadding = false
        return t
    }

    fun title(c: Context, s: String, p: Palette): TextView =
        text(c, s, 19f, p.text, true)

    fun label(c: Context, s: String, p: Palette): TextView {
        val t = text(c, s.uppercase(), 10.5f, p.muted, true)
        t.letterSpacing = 0.08f
        return t
    }

    fun card(c: Context, p: Palette): LinearLayout {
        val l = LinearLayout(c)
        l.orientation = LinearLayout.VERTICAL
        l.background = rounded(c, p.card, 18f, p.stroke, 1f)
        l.setPadding(c.dp(16f), c.dp(16f), c.dp(16f), c.dp(16f))
        l.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply { bottomMargin = c.dp(14f) }
        return l
    }

    fun row(c: Context, gravity: Int = Gravity.CENTER_VERTICAL): LinearLayout {
        val l = LinearLayout(c)
        l.orientation = LinearLayout.HORIZONTAL
        l.gravity = gravity
        return l
    }

    fun column(c: Context): LinearLayout {
        val l = LinearLayout(c)
        l.orientation = LinearLayout.VERTICAL
        return l
    }

    fun gap(c: Context, h: Float): View {
        val v = View(c)
        v.layoutParams = LinearLayout.LayoutParams(1, c.dp(h))
        return v
    }

    fun hgap(c: Context, w: Float): View {
        val v = View(c)
        v.layoutParams = LinearLayout.LayoutParams(c.dp(w), 1)
        return v
    }

    fun pill(c: Context, label: String, color: Int, bg: Int, size: Float = 10.5f): TextView {
        val t = text(c, label, size, color, true)
        t.setPadding(c.dp(9f), c.dp(4f), c.dp(9f), c.dp(4f))
        t.background = rounded(c, bg, 9f)
        return t
    }

    fun iconCircle(c: Context, g: GlyphView.G, color: Int, bg: Int, sizeDp: Int = 40): FrameLayout {
        val holder = FrameLayout(c)
        holder.background = rounded(c, bg, (sizeDp / 2).toFloat())
        val lp = LinearLayout.LayoutParams(c.dp(sizeDp.toFloat()), c.dp(sizeDp.toFloat()))
        holder.layoutParams = lp
        val glyph = GlyphView(c)
        glyph.set(g, color)
        val gs = c.dp((sizeDp * 0.52f))
        val flp = FrameLayout.LayoutParams(gs, gs)
        flp.gravity = Gravity.CENTER
        holder.addView(glyph, flp)
        return holder
    }

    fun input(c: Context, p: Palette, hint: String, value: String = ""): EditText {
        val e = EditText(c)
        e.hint = hint
        e.setText(value)
        e.setTextColor(p.text)
        e.setHintTextColor(p.dim)
        e.textSize = 15f
        e.background = rounded(c, p.card2, 14f, p.stroke, 1f)
        e.setPadding(c.dp(14f), c.dp(14f), c.dp(14f), c.dp(14f))
        e.isSingleLine = true
        e.inputType = InputType.TYPE_CLASS_TEXT
        e.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 15f)
        e.typeface = Typeface.create("monospace", Typeface.NORMAL)
        return e
    }

    fun scroll(c: Context): ScrollView {
        val s = ScrollView(c)
        s.isFillViewport = true
        s.overScrollMode = View.OVER_SCROLL_NEVER
        s.clipToPadding = false
        return s
    }

    fun pageBody(c: Context, p: Palette): LinearLayout {
        val body = LinearLayout(c)
        body.orientation = LinearLayout.VERTICAL
        body.setPadding(c.dp(16f), c.dp(10f), c.dp(16f), c.dp(20f))
        return body
    }

    /** "SELECT SECTION" bar — Craftland / Guild Glory / Like Bots.
     *  Har screen par available rehta hai, is liye user kabhi phans nahi sakta. */
    fun sectionBar(c: Context, p: Palette, current: String,
                   onPick: (String) -> Unit): View {
        val card = LinearLayout(c)
        card.orientation = LinearLayout.VERTICAL
        card.background = rounded(c, p.card, 16f, p.stroke, 1f)
        card.setPadding(c.dp(10f), c.dp(10f), c.dp(10f), c.dp(10f))
        val lbl = text(c, "SELECT SECTION", 9.5f, p.muted, true)
        lbl.letterSpacing = 0.12f
        card.addView(lbl)
        card.addView(gap(c, 8f))
        val row = row(c)
        val modes = listOf("craftland" to "Craftland",
                           "guild" to "Guild Glory",
                           "like" to "Like Bots")
        for ((i, m) in modes.withIndex()) {
            val on = current == m.first
            val box = LinearLayout(c)
            box.orientation = LinearLayout.HORIZONTAL
            box.gravity = Gravity.CENTER
            box.background = if (on) grad(c, p.accent1, p.accent2, 14f)
            else rounded(c, p.chip, 14f, p.stroke, 1f)
            val g = GlyphView(c)
            g.set(when (m.first) {
                "guild" -> GlyphView.G.USERS
                "like" -> GlyphView.G.BOLT
                else -> GlyphView.G.HOME
            }, if (on) p.onAccent else p.muted)
            val gs = c.dp(15f)
            g.layoutParams = LinearLayout.LayoutParams(gs, gs)
            box.addView(g)
            box.addView(text(c, " " + m.second, 10.5f, if (on) p.onAccent else p.text, true))
            box.isClickable = true
            box.setPadding(c.dp(10f), c.dp(11f), c.dp(10f), c.dp(11f))
            box.setOnClickListener { if (!on) onPick(m.first) }
            val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            if (i < modes.size - 1) lp.rightMargin = c.dp(6f)
            row.addView(box, lp)
        }
        card.addView(row)
        return card
    }

    fun divider(c: Context, p: Palette): View {
        val v = View(c)
        v.setBackgroundColor(p.stroke)
        v.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, 1
        ).apply { topMargin = c.dp(10f); bottomMargin = c.dp(10f) }
        return v
    }

    /* ---------------------------------------------------------------- toast */

    fun toast(host: ViewGroup?, c: Context, msg: String, p: Palette, ok: Boolean) {
        if (host == null) return
        val t = text(c, msg, 12.5f, if (ok) Color.WHITE else Color.WHITE, true)
        t.setPadding(c.dp(14f), c.dp(10f), c.dp(14f), c.dp(10f))
        val bg1 = if (ok) p.accent1 else p.red
        val bg2 = if (ok) p.accent2 else p.red
        t.background = grad(c, bg1, bg2, 14f)
        t.maxLines = 3
        val lp = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        )
        lp.gravity = Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL
        lp.bottomMargin = c.dp(96f)
        lp.leftMargin = c.dp(16f)
        lp.rightMargin = c.dp(16f)
        t.layoutParams = lp
        t.alpha = 0f
        t.translationY = c.dp(14f).toFloat()
        host.addView(t)
        t.animate().alpha(1f).translationY(0f).setDuration(160).start()
        t.postDelayed({
            t.animate().alpha(0f).translationY(c.dp(10f).toFloat()).setDuration(200).withEndAction {
                try { host.removeView(t) } catch (e: Exception) { }
            }.start()
        }, 2600)
    }

    /* ----------------------------------------------------------------- sheet */

    fun sheet(activity: android.app.Activity, p: Palette, title: String, body: View): Dialog {
        val d = Dialog(activity)
        d.requestWindowFeature(Window.FEATURE_NO_TITLE)
        val wrap = LinearLayout(activity)
        wrap.orientation = LinearLayout.VERTICAL
        wrap.background = rounded(activity, p.card, 22f, p.stroke, 1f)
        wrap.setPadding(activity.dp(18f), activity.dp(16f), activity.dp(18f), activity.dp(18f))

        val head = row(activity)
        val t = text(activity, title, 16f, p.text, true)
        head.addView(t, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        val close = iconCircle(activity, GlyphView.G.CLOSE, p.muted, p.chip, 30)
        close.setOnClickListener { d.dismiss() }
        head.addView(close)
        wrap.addView(head)
        wrap.addView(gap(activity, 12f))
        wrap.addView(body)

        val scroll = ScrollView(activity)
        scroll.addView(wrap)
        d.setContentView(scroll)
        val w = d.window
        if (w != null) {
            w.setBackgroundDrawable(rounded(activity, Color.TRANSPARENT, 0f))
            w.setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
            w.setGravity(Gravity.BOTTOM)
        }
        d.setOnShowListener {
            val win = d.window
            win?.setLayout(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
        }
        return d
    }

    fun shade(color: Int, factor: Float): Int {
        val a = Color.alpha(color)
        val r = (Color.red(color) * factor).toInt().coerceIn(0, 255)
        val g = (Color.green(color) * factor).toInt().coerceIn(0, 255)
        val b = (Color.blue(color) * factor).toInt().coerceIn(0, 255)
        return Color.argb(a, r, g, b)
    }

    fun alpha(color: Int, a: Float): Int {
        val al = (a * 255).toInt().coerceIn(0, 255)
        return Color.argb(al, Color.red(color), Color.green(color), Color.blue(color))
    }
}

/** Filled / outlined action button with optional glyph. */
class PillButton(c: Context, private val p: Palette) : LinearLayout(c) {

    val glyph = GlyphView(c)
    val label = TextView(c)
    private var kindName = "primary"

    init {
        orientation = HORIZONTAL
        gravity = Gravity.CENTER
        setPadding(c.dp(16f), 0, c.dp(16f), 0)
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(56f)
        )
        isClickable = true
        isFocusable = true
        val gs = c.dp(18f)
        glyph.layoutParams = LinearLayout.LayoutParams(gs, gs)
        label.textSize = 15f
        label.typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
        label.includeFontPadding = false
        val lp = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        lp.leftMargin = c.dp(9f)
        label.layoutParams = lp
        addView(glyph)
        addView(label)
        style("primary")
    }

    fun style(kind: String) {
        kindName = kind
        val c = context
        when (kind) {
            "primary" -> {
                background = UI.grad(c, p.accent1, p.accent2, 17f)
                label.setTextColor(p.onAccent)
                glyph.tint = p.onAccent
            }
            "green" -> {
                background = UI.grad(c, p.green, UI.shade(p.green, 0.72f), 17f)
                label.setTextColor(Color.WHITE)
                glyph.tint = Color.WHITE
            }
            "red" -> {
                background = UI.grad(c, p.red, UI.shade(p.red, 0.72f), 17f)
                label.setTextColor(Color.WHITE)
                glyph.tint = Color.WHITE
            }
            "ghost" -> {
                background = UI.rounded(c, p.card2, 17f, p.stroke, 1f)
                label.setTextColor(p.text)
                glyph.tint = p.muted
            }
            else -> {
                background = UI.rounded(c, p.chip, 17f, p.stroke, 1f)
                label.setTextColor(p.muted)
                glyph.tint = p.muted
            }
        }
        if (!isEnabled) alpha = 0.5f else alpha = 1f
    }

    fun setLabel(s: String) { label.text = s }

    fun setGlyph(g: GlyphView.G) { glyph.type = g }

    fun dim(on: Boolean) { alpha = if (on) 0.55f else 1f }
}

/** Small rounded progress bar. */
class LevelBar(c: Context, private val p: Palette) : View(c) {

    var percent: Float = 0f
        set(v) { field = v.coerceIn(0f, 1f); invalidate() }

    private val track = Paint(Paint.ANTI_ALIAS_FLAG)
    private val fill = Paint(Paint.ANTI_ALIAS_FLAG)
    private val rect = RectF()

    init {
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(10f)
        )
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val h = height.toFloat()
        val r = h / 2f
        track.color = p.chip
        rect.set(0f, 0f, width.toFloat(), h)
        canvas.drawRoundRect(rect, r, r, track)
        if (percent <= 0f) return
        val w = width * percent
        fill.color = p.accent1
        rect.set(0f, 0f, w, h)
        canvas.drawRoundRect(rect, r, r, fill)
        if (w > h) {
            fill.color = p.accent2
            rect.set(w - h, 0f, w, h)
            canvas.drawRoundRect(rect, r, r, fill)
        }
    }
}
