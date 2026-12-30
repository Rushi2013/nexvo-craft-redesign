package com.rushiapp.guild

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.view.View

/**
 * Vector icon drawn with Canvas — no XML drawables, no third-party icon packs.
 * All shapes are authored on a 24 x 24 grid and scaled to the view size.
 */
class GlyphView(context: Context) : View(context) {

    enum class G {
        PLAY, STOP, TRASH, BOLT, USERS, HOME, GEAR, SEARCH, DOWNLOAD, UPLOAD,
        CHECK, CLOSE, CHEVRON, BELL, WIFI, REFRESH, PLUS, MAP, PALETTE, SHIELD,
        INFO, COPY
    }

    var type: G = G.PLAY
        set(v) { field = v; invalidate() }

    var tint: Int = 0xFFFFFFFF.toInt()
        set(v) { field = v; invalidate() }

    private val fill = Paint(Paint.ANTI_ALIAS_FLAG).apply { style = Paint.Style.FILL }
    private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeCap = Paint.Cap.ROUND
        strokeJoin = Paint.Join.ROUND
    }
    private val path = Path()
    private val rect = RectF()

    fun set(g: G, color: Int): GlyphView {
        type = g
        tint = color
        return this
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val size = Math.min(width, height).toFloat()
        if (size <= 0f) return
        val scale = size / 24f
        canvas.save()
        canvas.translate((width - size) / 2f, (height - size) / 2f)
        canvas.scale(scale, scale)
        fill.color = tint
        line.color = tint
        line.strokeWidth = 2.0f
        line.style = Paint.Style.STROKE
        fill.style = Paint.Style.FILL
        try {
            paintGlyph(canvas)
        } catch (e: Exception) { }
        canvas.restore()
    }

    private fun paintGlyph(c: Canvas) {
        when (type) {
            G.PLAY -> {
                path.reset()
                path.moveTo(7f, 4.5f); path.lineTo(19.5f, 12f); path.lineTo(7f, 19.5f)
                path.close()
                fill.style = Paint.Style.FILL
                c.drawPath(path, fill)
            }
            G.STOP -> {
                rect.set(6f, 6f, 18f, 18f)
                c.drawRoundRect(rect, 3f, 3f, fill)
            }
            G.TRASH -> {
                rect.set(5.5f, 5.5f, 18.5f, 8f)
                c.drawRoundRect(rect, 1.6f, 1.6f, fill)
                path.reset()
                path.moveTo(7.6f, 9.5f); path.lineTo(16.4f, 9.5f)
                path.lineTo(15.4f, 20f); path.lineTo(8.6f, 20f); path.close()
                c.drawPath(path, fill)
                line.strokeWidth = 1.8f
                c.drawLine(12f, 2.5f, 12f, 4.8f, line)
            }
            G.BOLT -> {
                path.reset()
                path.moveTo(13.5f, 2.5f); path.lineTo(5.5f, 13.5f); path.lineTo(10.8f, 13.5f)
                path.lineTo(9.6f, 21.5f); path.lineTo(18.5f, 10f); path.lineTo(12.6f, 10f)
                path.close()
                c.drawPath(path, fill)
            }
            G.USERS -> {
                fill.style = Paint.Style.FILL
                c.drawCircle(9.2f, 8.6f, 3.5f, fill)
                c.drawCircle(16.6f, 9.6f, 2.7f, fill)
                rect.set(3.4f, 14f, 15f, 21f)
                c.drawRoundRect(rect, 3.4f, 3.4f, fill)
                rect.set(14.4f, 15.4f, 21.4f, 21f)
                c.drawRoundRect(rect, 2.8f, 2.8f, fill)
            }
            G.HOME -> {
                path.reset()
                path.moveTo(3f, 11.4f); path.lineTo(12f, 3.2f); path.lineTo(21f, 11.4f)
                line.strokeWidth = 2.2f
                c.drawPath(path, line)
                rect.set(6f, 11.2f, 18f, 20.6f)
                c.drawRoundRect(rect, 2f, 2f, fill)
            }
            G.GEAR -> {
                line.strokeWidth = 2.2f
                c.drawCircle(12f, 12f, 4.2f, line)
                c.drawCircle(12f, 12f, 1.6f, fill)
                for (i in 0 until 8) {
                    val a = Math.toRadians((i * 45).toDouble())
                    val x1 = 12f + (6.3f * Math.cos(a)).toFloat()
                    val y1 = 12f + (6.3f * Math.sin(a)).toFloat()
                    val x2 = 12f + (9.4f * Math.cos(a)).toFloat()
                    val y2 = 12f + (9.4f * Math.sin(a)).toFloat()
                    c.drawLine(x1, y1, x2, y2, line)
                }
            }
            G.SEARCH -> {
                line.strokeWidth = 2.2f
                c.drawCircle(10.5f, 10.5f, 6.2f, line)
                c.drawLine(15.2f, 15.2f, 20.5f, 20.5f, line)
            }
            G.DOWNLOAD -> {
                line.strokeWidth = 2.2f
                c.drawLine(12f, 3.5f, 12f, 15f, line)
                path.reset()
                path.moveTo(7f, 10.5f); path.lineTo(12f, 15.5f); path.lineTo(17f, 10.5f)
                c.drawPath(path, line)
                c.drawLine(4.5f, 20f, 19.5f, 20f, line)
            }
            G.UPLOAD -> {
                line.strokeWidth = 2.2f
                c.drawLine(12f, 15.5f, 12f, 4f, line)
                path.reset()
                path.moveTo(7f, 9f); path.lineTo(12f, 4f); path.lineTo(17f, 9f)
                c.drawPath(path, line)
                c.drawLine(4.5f, 20f, 19.5f, 20f, line)
            }
            G.CHECK -> {
                path.reset()
                path.moveTo(4.5f, 12.5f); path.lineTo(9.5f, 18f); path.lineTo(19.5f, 6f)
                line.strokeWidth = 2.6f
                c.drawPath(path, line)
            }
            G.CLOSE -> {
                line.strokeWidth = 2.4f
                c.drawLine(5.5f, 5.5f, 18.5f, 18.5f, line)
                c.drawLine(18.5f, 5.5f, 5.5f, 18.5f, line)
            }
            G.CHEVRON -> {
                path.reset()
                path.moveTo(9f, 4.5f); path.lineTo(16.5f, 12f); path.lineTo(9f, 19.5f)
                line.strokeWidth = 2.4f
                c.drawPath(path, line)
            }
            G.BELL -> {
                path.reset()
                rect.set(5.5f, 3.5f, 18.5f, 17f)
                path.addRoundRect(rect, 6.5f, 6.5f, Path.Direction.CW)
                fill.style = Paint.Style.FILL
                c.drawPath(path, fill)
                rect.set(3.5f, 15.5f, 20.5f, 18f)
                c.drawRoundRect(rect, 1.3f, 1.3f, fill)
                c.drawCircle(12f, 20.4f, 1.7f, fill)
            }
            G.WIFI -> {
                line.strokeWidth = 2.2f
                val r = RectF()
                for (i in 0 until 3) {
                    val pad = 2.0f + i * 3.2f
                    r.set(pad, pad + 1f, 24f - pad, 24f - pad + 9f)
                    c.drawArc(r, 200f, 140f, false, line)
                }
                c.drawCircle(12f, 19f, 1.7f, fill)
            }
            G.REFRESH -> {
                line.strokeWidth = 2.2f
                rect.set(4.5f, 4.5f, 19.5f, 19.5f)
                c.drawArc(rect, 40f, 280f, false, line)
                path.reset()
                path.moveTo(19.5f, 4.2f); path.lineTo(19.5f, 10f); path.lineTo(13.8f, 10f)
                path.close()
                c.drawPath(path, fill)
            }
            G.PLUS -> {
                line.strokeWidth = 2.6f
                c.drawLine(12f, 5f, 12f, 19f, line)
                c.drawLine(5f, 12f, 19f, 12f, line)
            }
            G.MAP -> {
                path.reset()
                path.moveTo(12f, 21.5f)
                path.cubicTo(12f, 21.5f, 4.5f, 14.5f, 4.5f, 9.5f)
                path.cubicTo(4.5f, 5.4f, 7.9f, 2.5f, 12f, 2.5f)
                path.cubicTo(16.1f, 2.5f, 19.5f, 5.4f, 19.5f, 9.5f)
                path.cubicTo(19.5f, 14.5f, 12f, 21.5f, 12f, 21.5f)
                path.close()
                c.drawPath(path, fill)
                fill.color = 0x33000000
                c.drawCircle(12f, 9.4f, 2.6f, fill)
            }
            G.PALETTE -> {
                line.strokeWidth = 2.2f
                c.drawCircle(12f, 12f, 8.6f, line)
                c.drawCircle(9f, 9.4f, 1.5f, fill)
                c.drawCircle(15f, 9.4f, 1.5f, fill)
                c.drawCircle(9.4f, 15f, 1.5f, fill)
                c.drawCircle(15f, 15f, 1.5f, fill)
            }
            G.SHIELD -> {
                path.reset()
                path.moveTo(12f, 2.6f)
                path.lineTo(20f, 6f)
                path.lineTo(20f, 12f)
                path.cubicTo(20f, 17f, 16.4f, 20.4f, 12f, 21.6f)
                path.cubicTo(7.6f, 20.4f, 4f, 17f, 4f, 12f)
                path.lineTo(4f, 6f)
                path.close()
                c.drawPath(path, fill)
            }
            G.INFO -> {
                line.strokeWidth = 2.2f
                c.drawCircle(12f, 12f, 8.8f, line)
                c.drawCircle(12f, 7.6f, 1.3f, fill)
                c.drawLine(12f, 11f, 12f, 17f, line)
            }
            G.COPY -> {
                rect.set(3.5f, 3.5f, 14f, 14f)
                line.strokeWidth = 2.0f
                c.drawRoundRect(rect, 2.2f, 2.2f, line)
                rect.set(9f, 9f, 20f, 20f)
                c.drawRoundRect(rect, 2.2f, 2.2f, fill)
            }
        }
    }

    companion object {
        fun make(ctx: Context, g: G, color: Int, sizeDp: Int): GlyphView {
            val v = GlyphView(ctx)
            v.set(g, color)
            val s = (sizeDp * ctx.resources.displayMetrics.density).toInt()
            v.layoutParams = android.widget.LinearLayout.LayoutParams(s, s)
            return v
        }
    }
}
