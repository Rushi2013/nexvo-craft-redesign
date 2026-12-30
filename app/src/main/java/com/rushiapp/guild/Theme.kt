package com.rushiapp.guild

import android.content.Context
import android.graphics.Color

/**
 * Runtime colour palettes for the four themes. The whole UI is built in Kotlin,
 * so a theme change simply rebuilds the view tree with a new palette.
 */
data class Palette(
    val name: String,
    val bgTop: Int,
    val bgBottom: Int,
    val card: Int,
    val card2: Int,
    val stroke: Int,
    val text: Int,
    val muted: Int,
    val dim: Int,
    val accent1: Int,
    val accent2: Int,
    val onAccent: Int,
    val green: Int,
    val red: Int,
    val orange: Int,
    val chip: Int,
    val light: Boolean
)

object Theme {

    const val ORDER = "dark,light,blue,purple"

    val names: List<String> = listOf("dark", "light", "blue", "purple")

    private val dark = Palette(
        name = "dark",
        bgTop = Color.parseColor("#05061A"),
        bgBottom = Color.parseColor("#120A2E"),
        card = Color.parseColor("#111A3D"),
        card2 = Color.parseColor("#0B1230"),
        stroke = Color.parseColor("#283A78"),
        text = Color.parseColor("#FFFFFF"),
        muted = Color.parseColor("#93A7E8"),
        dim = Color.parseColor("#6F81BD"),
        accent1 = Color.parseColor("#3B6DFF"),
        accent2 = Color.parseColor("#7C3AED"),
        onAccent = Color.WHITE,
        green = Color.parseColor("#22C55E"),
        red = Color.parseColor("#EF4444"),
        orange = Color.parseColor("#F97316"),
        chip = Color.parseColor("#18224C"),
        light = false
    )

    private val light = Palette(
        name = "light",
        bgTop = Color.parseColor("#EEF2FF"),
        bgBottom = Color.parseColor("#FFFFFF"),
        card = Color.WHITE,
        card2 = Color.parseColor("#F4F7FF"),
        stroke = Color.parseColor("#D3DCF5"),
        text = Color.parseColor("#0A1230"),
        muted = Color.parseColor("#5A6A95"),
        dim = Color.parseColor("#8592B8"),
        accent1 = Color.parseColor("#2563EB"),
        accent2 = Color.parseColor("#4F46E5"),
        onAccent = Color.WHITE,
        green = Color.parseColor("#12A150"),
        red = Color.parseColor("#DC2626"),
        orange = Color.parseColor("#EA580C"),
        chip = Color.parseColor("#E8EEFF"),
        light = true
    )

    private val blue = Palette(
        name = "blue",
        bgTop = Color.parseColor("#021A45"),
        bgBottom = Color.parseColor("#053A8F"),
        card = Color.parseColor("#06245C"),
        card2 = Color.parseColor("#052353"),
        stroke = Color.parseColor("#1E4C9A"),
        text = Color.parseColor("#EAF4FF"),
        muted = Color.parseColor("#A6C8FF"),
        dim = Color.parseColor("#7BA7E6"),
        accent1 = Color.parseColor("#1D6BFF"),
        accent2 = Color.parseColor("#22D3EE"),
        onAccent = Color.parseColor("#04122B"),
        green = Color.parseColor("#16A34A"),
        red = Color.parseColor("#EF4444"),
        orange = Color.parseColor("#F97316"),
        chip = Color.parseColor("#0A3573"),
        light = false
    )

    private val purple = Palette(
        name = "purple",
        bgTop = Color.parseColor("#1A0430"),
        bgBottom = Color.parseColor("#43096B"),
        card = Color.parseColor("#2B0A52"),
        card2 = Color.parseColor("#240844"),
        stroke = Color.parseColor("#5B1E92"),
        text = Color.parseColor("#F5EBFF"),
        muted = Color.parseColor("#C9A8F0"),
        dim = Color.parseColor("#A87BD6"),
        accent1 = Color.parseColor("#A855F7"),
        accent2 = Color.parseColor("#EC4899"),
        onAccent = Color.WHITE,
        green = Color.parseColor("#22C55E"),
        red = Color.parseColor("#F43F5E"),
        orange = Color.parseColor("#FB923C"),
        chip = Color.parseColor("#3A0F68"),
        light = false
    )

    fun palette(name: String?): Palette = when (name) {
        "light" -> light
        "blue" -> blue
        "purple" -> purple
        else -> dark
    }

    fun current(ctx: Context): Palette = palette(Prefs.theme)

    fun next(name: String?): String {
        val i = names.indexOf(name ?: "dark").let { if (it < 0) 0 else it }
        return names[(i + 1) % names.size]
    }

    fun label(name: String?): String = when (name) {
        "light" -> "Light"
        "blue" -> "Blue"
        "purple" -> "Purple"
        else -> "Dark"
    }

    fun swatch(name: String): Int = palette(name).accent1
}
