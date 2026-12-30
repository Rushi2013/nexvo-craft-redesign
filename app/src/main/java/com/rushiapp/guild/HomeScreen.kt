package com.rushiapp.guild

import android.graphics.Color
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject

class HomeScreen(a: MainActivity) : Screen(a) {

    private var statTotal: TextView? = null
    private var statOnline: TextView? = null
    private var statOffline: TextView? = null
    private var selPill: TextView? = null
    private var runPill: TextView? = null
    private var verPill: TextView? = null

    private val chips = ArrayList<TextView>()
    private val regionPills = ArrayList<TextView>()

    private var genBtn: PillButton? = null
    private var genCard: LinearLayout? = null
    private var genTitle: TextView? = null
    private var genSub: TextView? = null
    private var genPct: TextView? = null
    private var genBar: LevelBar? = null
    private var genStop: PillButton? = null
    private var genErr: TextView? = null
    private var logsTv: TextView? = null
    private var logsScroll: ScrollView? = null
    private var logsCount: TextView? = null

    private var mapInput: EditText? = null
    private var runBtn: PillButton? = null
    private var floatBtn: PillButton? = null
    private var uptime: TextView? = null
    private var created: TextView? = null

    private val guild = Prefs.isGuild()
    private var statGlory: TextView? = null
    private var statGroups: TextView? = null
    private var guildInfo: TextView? = null
    private var guildStarted: TextView? = null
    private var guildDone: TextView? = null
    private var guildGroupsMini: TextView? = null
    private var guildStartRow: LinearLayout? = null
    private var guildJoinTxt: TextView? = null
    private var guildRankedBtn: PillButton? = null
    private var guildClassicBtn: PillButton? = null
    private var guildAllJoined = false
    private val modePills = ArrayList<TextView>()
    private var joinPill: TextView? = null
    private var boostPill: TextView? = null

    private var wasRunning = false
    private var wasGen = false
    private var genHideAt = 0L
    private val handler = Handler(Looper.getMainLooper())

    /* ------------------------------------------------------------------ build */

    override fun build(): View {
        val c = a
        val scroll = UI.scroll(c)
        val body = UI.pageBody(c, p)
        scroll.addView(body)

        body.addView(header())
        body.addView(UI.gap(c, 12f))
        body.addView(sectionSwitch())
        body.addView(UI.gap(c, 12f))
        body.addView(statsRow())
        body.addView(UI.gap(c, 4f))
        body.addView(generateCard())
        body.addView(genProgressCard())
        body.addView(runnerCard())
        body.addView(logsCard())

        val foot = UI.text(c, "RUSHI MODS v1.0 · @rushikeshsapkal_96k", 10f, p.dim)
        foot.gravity = Gravity.CENTER
        foot.setPadding(0, c.dp(6f), 0, c.dp(4f))
        body.addView(foot)

        genCard?.visibility = View.GONE
        updateChips()
        updateRegions()
        return scroll
    }

    private fun header(): View {
        val c = a
        val head = UI.row(c)
        val mark = CircleLogoView(c)
        mark.setRingColor(p.accent1)
        val mkLp = LinearLayout.LayoutParams(c.dp(40f), c.dp(40f))
        mkLp.rightMargin = c.dp(10f)
        head.addView(mark, mkLp)
        val col = UI.column(c)
        col.addView(UI.text(c, "RUSHI MODS", 20f, p.text, true))
        val sub = UI.text(
            c,
            if (guild) "GUILD GLORY · FREE FIRE BOT CONTROL" else "CRAFTLAND · FREE FIRE BOT CONTROL",
            9.5f, p.muted, true
        )
        sub.letterSpacing = 0.1f
        col.addView(sub)
        head.addView(col, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        runPill = UI.pill(c, "IDLE", p.muted, p.chip)
        head.addView(runPill)
        head.addView(iconBtn(GlyphView.G.PALETTE) { a.cycleTheme() })
        head.addView(iconBtn(GlyphView.G.BELL) { showLicense() })
        return head
    }

    /** Header ka "Select Section" — Craftland / Guild Glory. */
    private fun sectionSwitch(): View {
        val c = a
        val card = LinearLayout(c)
        card.orientation = LinearLayout.VERTICAL
        card.background = UI.rounded(c, p.card, 16f, p.stroke, 1f)
        card.setPadding(c.dp(10f), c.dp(10f), c.dp(10f), c.dp(10f))

        val lbl = UI.text(c, "SELECT SECTION", 9.5f, p.muted, true)
        lbl.letterSpacing = 0.12f
        card.addView(lbl)
        card.addView(UI.gap(c, 8f))

        val row = UI.row(c)
        val modes = listOf("craftland" to "Craftland", "guild" to "Guild Glory")
        for ((i, m) in modes.withIndex()) {
            val on = (m.first == "guild") == guild
            val box = LinearLayout(c)
            box.orientation = LinearLayout.HORIZONTAL
            box.gravity = Gravity.CENTER
            box.background = if (on) UI.grad(c, p.accent1, p.accent2, 14f)
            else UI.rounded(c, p.chip, 14f, p.stroke, 1f)
            val g = GlyphView(c)
            g.set(if (m.first == "guild") GlyphView.G.USERS else GlyphView.G.HOME,
                if (on) p.onAccent else p.muted)
            val gs = c.dp(15f)
            g.layoutParams = LinearLayout.LayoutParams(gs, gs)
            box.addView(g)
            val t = UI.text(c, "  " + m.second, 12.5f, if (on) p.onAccent else p.text, true)
            box.addView(t)
            box.isClickable = true
            box.setPadding(c.dp(10f), c.dp(11f), c.dp(10f), c.dp(11f))
            box.setOnClickListener {
                if (m.first != Prefs.section) a.switchSection(m.first)
            }
            val lp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            lp.rightMargin = if (i == 0) c.dp(8f) else 0
            row.addView(box, lp)
        }
        card.addView(row)
        return card
    }

    private fun iconBtn(g: GlyphView.G, onClick: () -> Unit): FrameLayout {
        val c = a
        val holder = UI.iconCircle(c, g, p.muted, p.chip, 38)
        val lp = LinearLayout.LayoutParams(c.dp(38f), c.dp(38f))
        lp.leftMargin = c.dp(8f)
        holder.layoutParams = lp
        holder.isClickable = true
        holder.setOnClickListener { onClick() }
        return holder
    }

    private fun statsRow(): View {
        val c = a
        val row = UI.row(c)
        if (guild) {
            val glory = statCard("Total Guild Glory", GlyphView.G.BOLT, p.accent2)
            val groups = statCard("Groups", GlyphView.G.USERS, p.accent1)
            val online = statCard("Online", GlyphView.G.WIFI, p.green)
            statGlory = glory.second
            statGroups = groups.second
            statOnline = online.second
            val p1 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            p1.rightMargin = c.dp(8f)
            row.addView(glory.first, p1)
            val p2 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            p2.rightMargin = c.dp(8f)
            row.addView(groups.first, p2)
            row.addView(online.first, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
            return row
        }
        val total = statCard("Total", GlyphView.G.USERS, p.accent1)
        val online = statCard("Online", GlyphView.G.WIFI, p.green)
        val offline = statCard("Offline", GlyphView.G.WIFI, p.red)
        statTotal = total.second
        statOnline = online.second
        statOffline = offline.second
        val lp1 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        lp1.rightMargin = c.dp(8f)
        row.addView(total.first, lp1)
        val lp2 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        lp2.rightMargin = c.dp(8f)
        row.addView(online.first, lp2)
        row.addView(offline.first, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        return row
    }

    private fun statCard(label: String, g: GlyphView.G, color: Int): Pair<View, TextView> {
        val c = a
        val card = LinearLayout(c)
        card.orientation = LinearLayout.VERTICAL
        card.background = UI.rounded(c, p.card, 16f, p.stroke, 1f)
        card.setPadding(c.dp(12f), c.dp(12f), c.dp(12f), c.dp(12f))

        val tile = UI.iconCircle(c, g, color, UI.alpha(color, 0.16f), 28)
        card.addView(tile)
        card.addView(UI.gap(c, 8f))
        card.addView(UI.text(c, label, 10.5f, p.muted, true))
        val value = UI.text(c, "0", 21f, p.text, true)
        card.addView(value)
        return card to value
    }

    private fun generateCard(): View {
        val c = a
        val card = UI.card(c, p)

        val head = UI.row(c)
        head.addView(UI.title(c, "Select Accounts", p),
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        selPill = UI.pill(
            c,
            (if (guild) Prefs.guildCount else Prefs.genCount).toString() + " selected",
            p.accent1, UI.alpha(p.accent1, 0.16f)
        )
        head.addView(selPill)
        card.addView(head)
        card.addView(UI.gap(c, 12f))

        val counts = if (guild) Fmt.guildPresets else Fmt.presets
        var i = 0
        while (i < counts.size) {
            val row = UI.row(c)
            var j = 0
            val perRow = if (guild) 4 else 3
            while (j < perRow && i + j < counts.size) {
                val n = counts[i + j]
                val chip = chipView(n.toString())
                val lp = LinearLayout.LayoutParams(0, c.dp(46f), 1f)
                lp.rightMargin = if (j < perRow - 1) c.dp(6f) else 0
                row.addView(chip, lp)
                chips.add(chip)
                j++
            }
            card.addView(row)
            if (i + perRow < counts.size) card.addView(UI.gap(c, 8f))
            i += perRow
        }

        card.addView(UI.gap(c, 16f))
        card.addView(UI.label(c, "Server Select", p))
        card.addView(UI.gap(c, 8f))

        val hs = HorizontalScrollView(c)
        hs.isHorizontalScrollBarEnabled = false
        val strip = UI.row(c)
        strip.setPadding(0, 0, c.dp(8f), 0)
        for (code in Fmt.regions) {
            val tp = TextView(c)
            tp.text = code
            tp.textSize = 12f
            tp.typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.BOLD)
            tp.setPadding(c.dp(14f), c.dp(9f), c.dp(14f), c.dp(9f))
            tp.isClickable = true
            tp.setOnClickListener {
                Prefs.region = code
                updateRegions()
                a.toast("Server: " + Fmt.regionName(code))
            }
            val lp = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
            )
            lp.rightMargin = c.dp(8f)
            strip.addView(tp, lp)
            regionPills.add(tp)
        }
        hs.addView(strip)
        card.addView(hs)

        card.addView(UI.gap(c, 16f))
        val gen = PillButton(c, p)
        gen.setLabel(if (guild) "Generate Guild Accounts" else "Generate Accounts")
        gen.setGlyph(GlyphView.G.BOLT)
        gen.setOnClickListener { doGenerate() }
        card.addView(gen)
        genBtn = gen
        return card
    }

    private fun chipView(label: String): TextView {
        val c = a
        val t = TextView(c)
        t.text = label
        t.gravity = Gravity.CENTER
        t.textSize = 14f
        t.typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.BOLD)
        t.isClickable = true
        t.setOnClickListener {
            val n = label.toIntOrNull() ?: 10
            if (guild) Prefs.guildCount = n else Prefs.genCount = n
            updateChips()
        }
        return t
    }

    private fun updateChips() {
        val c = a
        val sel = if (guild) Prefs.guildCount else Prefs.genCount
        for (v in chips) {
            val on = (v.text.toString().toIntOrNull() ?: 0) == sel
            v.background = if (on) UI.grad(c, p.accent1, p.accent2, 13f)
            else UI.rounded(c, p.chip, 13f, p.stroke, 1f)
            v.setTextColor(if (on) p.onAccent else p.text)
        }
        selPill?.text = (if (guild) Prefs.guildCount else Prefs.genCount).toString() + " selected"
    }

    private fun optionPill(c: android.content.Context, label: String): TextView {
        val t = TextView(c)
        t.text = label
        t.gravity = Gravity.CENTER
        t.textSize = 11f
        t.typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.BOLD)
        t.setPadding(c.dp(8f), c.dp(9f), c.dp(8f), c.dp(9f))
        return t
    }

    private fun updateModePills() {
        val c = a
        val modes = listOf("BR_RANK", "BR_CLASSIC")
        for ((i, v) in modePills.withIndex()) {
            val on = Prefs.guildMode == modes[i]
            v.background = if (on) UI.grad(c, p.accent1, p.accent2, 13f)
            else UI.rounded(c, p.chip, 13f, p.stroke, 1f)
            v.setTextColor(if (on) p.onAccent else p.text)
        }
    }

    private fun updateOptionPills() {
        val c = a
        for ((pill, on, color) in listOf(
            Triple(joinPill, Prefs.guildAutoJoin, p.green),
            Triple(boostPill, Prefs.guildBoost, p.accent2)
        )) {
            val v = pill ?: continue
            v.background = if (on) UI.rounded(c, UI.alpha(color, 0.18f), 12f, UI.alpha(color, 0.55f), 1f)
            else UI.rounded(c, p.chip, 12f, p.stroke, 1f)
            v.setTextColor(if (on) color else p.muted)
        }
    }

    private fun updateRegions() {
        val c = a
        for (v in regionPills) {
            val on = v.text.toString() == Prefs.region
            v.background = if (on) UI.grad(c, p.accent1, p.accent2, 12f)
            else UI.rounded(c, p.chip, 12f, p.stroke, 1f)
            v.setTextColor(if (on) p.onAccent else p.muted)
        }
    }

    private fun genProgressCard(): View {
        val c = a
        val card = UI.card(c, p)

        val top = UI.row(c)
        val bolt = UI.iconCircle(c, GlyphView.G.BOLT, p.accent2, UI.alpha(p.accent2, 0.18f), 38)
        top.addView(bolt)
        val col = UI.column(c)
        val t = UI.text(c, "Generating accounts…", 14f, p.text, true)
        val s = UI.text(c, "Engine chal rahi hai", 11f, p.muted)
        col.addView(t)
        col.addView(s)
        genTitle = t
        genSub = s
        val clp = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        clp.leftMargin = c.dp(10f)
        top.addView(col, clp)
        genPct = UI.text(c, "0%", 14f, p.accent2, true)
        top.addView(genPct)
        card.addView(top)

        card.addView(UI.gap(c, 12f))
        val bar = LevelBar(c, p)
        card.addView(bar)
        genBar = bar

        card.addView(UI.gap(c, 12f))
        val stop = PillButton(c, p)
        stop.style("ghost")
        stop.setLabel("Stop Generation")
        stop.setGlyph(GlyphView.G.STOP)
        stop.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(46f)
        )
        stop.setOnClickListener {
            Api.post("/api/generate-accounts/stop", JSONObject()) { code, o ->
                a.toast(if (o != null) Api.str(o, "message", "Stop bheja gaya") else "Stop fail", code / 100 == 2)
            }
        }
        card.addView(stop)

        val errLine = UI.text(c, "", 10.5f, p.red)
        errLine.setPadding(0, c.dp(10f), 0, 0)
        errLine.visibility = View.GONE
        card.addView(errLine)
        genErr = errLine

        genStop = stop
        genCard = card
        return card
    }

    private fun runnerCard(): View {
        val c = a
        val card = UI.card(c, p)

        card.addView(UI.title(c, if (guild) "Guild Match Runner" else "Match Runner", p))
        card.addView(UI.text(
            c,
            if (guild) "Guild UID daalo — 4-4 ke group (squad) ban kar bots matches khelenge"
            else "Free Fire map code daalo — bots usi match me join karenge",
            11f, p.muted
        ))
        card.addView(UI.gap(c, 12f))

        card.addView(UI.label(c, if (guild) "Guild UID" else "Free Fire Map Code", p))
        card.addView(UI.gap(c, 6f))
        val input = UI.input(
            c, p,
            if (guild) "Guild UID (jaise 67482913)" else "Map code / #FREEFIRE…",
            if (guild) Prefs.guildUid else Prefs.mapCode
        )
        input.setOnFocusChangeListener { _, _ ->
            if (guild) Prefs.guildUid = input.text.toString().trim()
            else Prefs.mapCode = input.text.toString().trim()
        }
        card.addView(input)
        mapInput = input

        val tools = UI.row(c)
        val paste = UI.pill(c, "PASTE", p.accent1, UI.alpha(p.accent1, 0.14f))
        paste.isClickable = true
        paste.setOnClickListener { pasteMap(input) }
        val clear = UI.pill(c, "CLEAR", p.muted, p.chip)
        clear.isClickable = true
        clear.setOnClickListener {
            input.setText("")
            if (guild) Prefs.guildUid = "" else Prefs.mapCode = ""
        }
        tools.addView(paste)
        tools.addView(UI.hgap(c, 8f))
        tools.addView(clear)
        val tl = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        tl.topMargin = c.dp(10f)
        card.addView(tools, tl)

        if (guild) {
            card.addView(UI.gap(c, 14f))
            val gstats = UI.row(c)
            val groups = miniCard("GROUPS", "0", GlyphView.G.USERS)
            val started = miniCard("STARTED", "0", GlyphView.G.PLAY)
            val done = miniCard("DONE", "0", GlyphView.G.REFRESH)
            guildGroupsMini = groups.second
            guildStarted = started.second
            guildDone = done.second
            val g1 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            g1.rightMargin = c.dp(8f)
            gstats.addView(groups.first, g1)
            val g2 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            g2.rightMargin = c.dp(8f)
            gstats.addView(started.first, g2)
            gstats.addView(done.first, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
            card.addView(gstats)
            card.addView(UI.gap(c, 8f))
            guildInfo = UI.text(c, "4 per group · max 4 groups live", 10f, p.dim)
            card.addView(guildInfo)

            /* ---- BR mode select (reference: Select BR mode) ---- */
            card.addView(UI.gap(c, 14f))
            card.addView(UI.label(c, "Select BR Mode", p))
            card.addView(UI.gap(c, 6f))
            val modes = UI.row(c)
            for ((idx, m) in listOf("BR_RANK" to "BR Ranked", "BR_CLASSIC" to "BR Classic").withIndex()) {
                val tp = TextView(c)
                tp.text = m.second
                tp.textSize = 12f
                tp.gravity = Gravity.CENTER
                tp.typeface = android.graphics.Typeface.create("sans-serif-medium", android.graphics.Typeface.BOLD)
                tp.setPadding(c.dp(10f), c.dp(10f), c.dp(10f), c.dp(10f))
                tp.isClickable = true
                tp.setOnClickListener {
                    Prefs.guildMode = m.first
                    updateModePills()
                }
                val lp = LinearLayout.LayoutParams(0, c.dp(42f), 1f)
                lp.rightMargin = if (idx == 0) c.dp(8f) else 0
                modes.addView(tp, lp)
                modePills.add(tp)
            }
            card.addView(modes)
            updateModePills()

            /* ---- auto guild join + glory boost toggles ---- */
            card.addView(UI.gap(c, 12f))
            val toggles = UI.row(c)
            val join = optionPill(c, "Auto Guild Join")
            join.isClickable = true
            join.setOnClickListener {
                Prefs.guildAutoJoin = !Prefs.guildAutoJoin
                updateOptionPills()
            }
            joinPill = join
            val boost = optionPill(c, "Glory Boost 1000/10m")
            boost.isClickable = true
            boost.setOnClickListener {
                Prefs.guildBoost = !Prefs.guildBoost
                updateOptionPills()
            }
            boostPill = boost
            val tlp1 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            tlp1.rightMargin = c.dp(8f)
            toggles.addView(join, tlp1)
            toggles.addView(boost, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
            card.addView(toggles)
            updateOptionPills()

            /* ---- guild join: bots ko guild me daalo ---- */
            card.addView(UI.gap(c, 12f))
            val joinRow = UI.row(c)
            val joinBtn = PillButton(c, p)
            joinBtn.style("green")
            joinBtn.setLabel("Guild Join")
            joinBtn.setGlyph(GlyphView.G.PLAY)
            joinBtn.setOnClickListener { joinGuild(false) }
            val verifyBtn = PillButton(c, p)
            verifyBtn.style("ghost")
            verifyBtn.setLabel("Verify Join")
            verifyBtn.setGlyph(GlyphView.G.GEAR)
            verifyBtn.setOnClickListener { joinGuild(true) }
            val jlp1 = LinearLayout.LayoutParams(0, c.dp(46f), 1f)
            jlp1.rightMargin = c.dp(8f)
            joinRow.addView(joinBtn, jlp1)
            joinRow.addView(verifyBtn, LinearLayout.LayoutParams(0, c.dp(46f), 1f))
            card.addView(joinRow)
            card.addView(UI.gap(c, 6f))
            val jt = UI.text(c, "Guild join 0/0 · pehle generate karo", 10f, p.dim)
            card.addView(jt)
            guildJoinTxt = jt
        }

        card.addView(UI.gap(c, 14f))
        if (guild) {
            /* ---- do start buttons: BR Ranked / BR Classic ---- */
            val starts = UI.row(c)
            val ranked = PillButton(c, p)
            ranked.setLabel("BR Ranked")
            ranked.setGlyph(GlyphView.G.PLAY)
            ranked.setOnClickListener { startGuild("BR_RANK") }
            guildRankedBtn = ranked
            val classic = PillButton(c, p)
            classic.style("ghost")
            classic.setLabel("BR Classic")
            classic.setGlyph(GlyphView.G.PLAY)
            classic.setOnClickListener { startGuild("BR_CLASSIC") }
            guildClassicBtn = classic
            val lp1 = LinearLayout.LayoutParams(0, c.dp(50f), 1f)
            lp1.rightMargin = c.dp(8f)
            starts.addView(ranked, lp1)
            starts.addView(classic, LinearLayout.LayoutParams(0, c.dp(50f), 1f))
            card.addView(starts)
            guildStartRow = starts
        }

        val run = PillButton(c, p)
        run.setLabel("Start")
        run.setGlyph(GlyphView.G.PLAY)
        run.setOnClickListener { toggleRun() }
        card.addView(run)
        runBtn = run
        if (guild) run.visibility = View.GONE

        card.addView(UI.gap(c, 10f))
        val fl = PillButton(c, p)
        fl.style("ghost")
        fl.setLabel("Start Floating Window")
        fl.setGlyph(GlyphView.G.INFO)
        fl.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(50f)
        )
        fl.setOnClickListener { toggleFloat() }
        card.addView(fl)
        floatBtn = fl

        card.addView(UI.gap(c, 14f))
        val minis = UI.row(c)
        val up = miniCard("UPTIME", "00:00:00", GlyphView.G.REFRESH)
        val cr = miniCard("ACCOUNTS", "0", GlyphView.G.USERS)
        uptime = up.second
        created = cr.second
        val ml1 = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        ml1.rightMargin = c.dp(8f)
        minis.addView(up.first, ml1)
        minis.addView(cr.first, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        card.addView(minis)

        card.addView(UI.gap(c, 12f))
        verPill = UI.pill(c, "v1.0 · native", p.dim, p.chip, 10f)
        card.addView(verPill)
        return card
    }

    private fun miniCard(label: String, value: String, g: GlyphView.G): Pair<View, TextView> {
        val c = a
        val box = LinearLayout(c)
        box.orientation = LinearLayout.VERTICAL
        box.background = UI.rounded(c, p.card2, 14f, p.stroke, 1f)
        box.setPadding(c.dp(12f), c.dp(10f), c.dp(12f), c.dp(10f))
        val top = UI.row(c)
        val glyph = GlyphView(c)
        glyph.set(g, p.muted)
        val gs = c.dp(13f)
        glyph.layoutParams = LinearLayout.LayoutParams(gs, gs)
        top.addView(glyph)
        val l = UI.text(c, label, 9.5f, p.muted, true)
        l.letterSpacing = 0.08f
        val lp = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        lp.leftMargin = c.dp(6f)
        top.addView(l, lp)
        box.addView(top)
        box.addView(UI.gap(c, 6f))
        val v = UI.text(c, value, 16f, p.text, true)
        v.typeface = android.graphics.Typeface.create("monospace", android.graphics.Typeface.BOLD)
        box.addView(v)
        return box to v
    }

    /* ------------------------------------------------------------------ logs */

    private fun logsCard(): View {
        val c = a
        val card = UI.card(c, p)

        val head = UI.row(c)
        head.addView(UI.title(c, "Live Logs", p),
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        logsCount = UI.pill(c, "0", p.accent1, UI.alpha(p.accent1, 0.16f))
        head.addView(logsCount)
        card.addView(head)
        card.addView(UI.text(c, "Bots ke latest logs — join, likes, errors", 10.5f, p.muted))
        card.addView(UI.gap(c, 10f))

        val tools = UI.row(c)
        val copy = logTool("Copy Logs", GlyphView.G.COPY, p.accent1) { copyLogs() }
        val clear = logTool("Clear Logs", GlyphView.G.TRASH, p.red) { clearLogs() }
        val lp1 = LinearLayout.LayoutParams(0, c.dp(40f), 1f)
        lp1.rightMargin = c.dp(8f)
        tools.addView(copy, lp1)
        tools.addView(clear, LinearLayout.LayoutParams(0, c.dp(40f), 1f))
        card.addView(tools)

        card.addView(UI.gap(c, 10f))
        val sc = ScrollView(c)
        sc.isVerticalScrollBarEnabled = true
        sc.background = UI.rounded(c, p.card2, 12f, p.stroke, 1f)
        val tv = TextView(c)
        tv.setTextColor(p.dim)
        tv.textSize = 9.5f
        tv.typeface = android.graphics.Typeface.create("monospace", android.graphics.Typeface.NORMAL)
        tv.setPadding(c.dp(10f), c.dp(10f), c.dp(10f), c.dp(10f))
        tv.setLineSpacing(c.dp(1.5f).toFloat(), 1f)
        tv.text = "Abhi koi log nahi — Generate ya Start dabao"
        sc.addView(tv)
        card.addView(sc, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(190f)
        ))
        logsTv = tv
        logsScroll = sc

        render(a.logLines)
        return card
    }

    private fun logTool(label: String, g: GlyphView.G, color: Int, onClick: () -> Unit): LinearLayout {
        val c = a
        val box = LinearLayout(c)
        box.orientation = LinearLayout.HORIZONTAL
        box.gravity = Gravity.CENTER
        box.background = UI.rounded(c, UI.alpha(color, 0.14f), 12f, UI.alpha(color, 0.45f), 1f)
        box.isClickable = true
        box.setOnClickListener { onClick() }
        val glyph = GlyphView(c)
        glyph.set(g, color)
        val gs = c.dp(14f)
        glyph.layoutParams = LinearLayout.LayoutParams(gs, gs)
        box.addView(glyph)
        val t = UI.text(c, " " + label, 11.5f, color, true)
        box.addView(t)
        return box
    }

    fun onLogs(lines: List<String>) {
        render(lines)
    }

    private fun render(lines: List<String>) {
        val tv = logsTv ?: return
        val c = a
        logsCount?.text = lines.size.toString()
        if (lines.isEmpty()) {
            tv.text = "Abhi koi log nahi — Generate ya Start dabao"
            return
        }
        val from = Math.max(0, lines.size - 160)
        val sb = StringBuilder()
        for (i in from until lines.size) {
            if (sb.isNotEmpty()) sb.append("\n")
            sb.append(lines[i])
        }
        tv.text = sb.toString()
        logsScroll?.post {
            try { logsScroll?.fullScroll(View.FOCUS_DOWN) } catch (e: Exception) { }
        }
    }

    private fun copyLogs() {
        try {
            val cm = a.getSystemService(android.content.Context.CLIPBOARD_SERVICE)
                as android.content.ClipboardManager
            val text = if (a.logLines.isEmpty()) "Rushi Mods — koi log nahi" else a.logLines.joinToString("\n")
            cm.setPrimaryClip(android.content.ClipData.newPlainText("Rushi Mods logs", text))
            a.toast("Logs copy ho gaye (" + a.logLines.size + " lines)")
        } catch (e: Exception) {
            a.toast("Copy fail", false)
        }
    }

    private fun clearLogs() {
        Api.post("/api/logs/clear", JSONObject()) { code, o ->
            if (code / 100 == 2) {
                a.logLines.clear()
                render(a.logLines)
                if (Floating.isShowing) Floating.update(a)
                a.toast("Logs clear ho gaye")
            } else {
                a.toast("Clear fail", false)
            }
        }
    }

    /* --------------------------------------------------------------- actions */

    private fun pasteMap(input: EditText) {
        try {
            val cm = a.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
            val clip = cm.primaryClip
            if (clip != null && clip.itemCount > 0) {
                val txt = clip.getItemAt(0).coerceToText(a).toString().trim()
                if (txt.isNotEmpty()) {
                    input.setText(txt)
                    Prefs.mapCode = txt
                    a.toast(if (guild) "Guild UID paste ho gaya" else "Map code paste ho gaya")
                    return
                }
            }
            a.toast("Clipboard khali hai", false)
        } catch (e: Exception) {
            a.toast("Paste fail", false)
        }
    }

    private fun doGenerate() {
        val count = if (guild) Prefs.guildCount else Prefs.genCount
        val region = if (Prefs.region == "ALL") "IND" else Prefs.region
        val body = JSONObject()
        try {
            body.put("count", count)
            body.put("region", region)
            body.put("threads", if (count >= 400) 400 else if (count >= 100) 128 else 64)
        } catch (e: Exception) { }
        genBtn?.isEnabled = false
        genBtn?.dim(true)
        a.toast(
            (if (guild) "Guild accounts generate: " else "Generate start: ") + count +
                " accounts (" + Fmt.regionName(region) + ")"
        )
        Api.post("/api/generate-accounts", body) { code, o ->
            genBtn?.isEnabled = true
            genBtn?.dim(false)
            val msg = if (o != null) Api.str(o, "message", "") else ""
            a.toast(msg.ifBlank { if (code / 100 == 2) "Generate start" else "Generate fail" }, code / 100 == 2)
            genCard?.visibility = View.VISIBLE
            wasGen = true
        }
    }

    private fun toggleRun() {
        if (guild) {
            toggleRunGuild()
            return
        }
        val input = mapInput
        val code = input?.text?.toString()?.trim() ?: ""
        val running = a.status?.optBoolean("running", false) ?: false
        if (running) {
            Api.post("/api/stop", JSONObject()) { c2, o ->
                a.toast(if (o != null) Api.str(o, "message", "Stopped") else "Stop fail", c2 / 100 == 2)
            }
            return
        }
        if (code.isEmpty()) {
            a.toast("Pehle Free Fire map code daalo", false)
            input?.requestFocus()
            return
        }
        Prefs.mapCode = code

        val region = Prefs.region
        val pool = ArrayList<String>()
        for (i in 0 until a.accounts.length()) {
            val o = a.accounts.optJSONObject(i) ?: continue
            val st = o.optString("status", "")
            if (st == "banned") continue
            if (region != "ALL" && Fmt.region(o) != region) continue
            pool.add(o.optString("uid", ""))
        }
        if (pool.isEmpty()) {
            a.toast("Is server (" + Fmt.regionName(region) + ") ka koi account nahi — pehle generate/import karo", false)
            return
        }
        val uids = JSONArray()
        for (u in pool) uids.put(u)

        val body = JSONObject()
        try {
            body.put("map_code", code)
            body.put("max_matches", Math.max(1000, pool.size))
            body.put("rejoin_delay", 320)
            body.put("lifetime", 320)
            body.put("selected_uids", uids)
            body.put("region", if (region == "ALL") "" else region)
        } catch (e: Exception) { }

        runBtn?.isEnabled = false
        runBtn?.dim(true)
        Api.post("/api/start", body) { c2, o ->
            runBtn?.isEnabled = true
            runBtn?.dim(false)
            val msg = if (o != null) Api.str(o, "message", "") else ""
            val ok = c2 / 100 == 2 && (o == null || o.optBoolean("ok", true))
            a.toast(msg.ifBlank { if (ok) "Session started" else "Start fail" }, ok)
            if (ok) a.toast(pool.size.toString() + " bots map " + code + " me join kar rahe hain")
        }
    }

    /** BR Ranked / BR Classic button — mode ke saath guild run start. */
    private fun startGuild(mode: String) {
        if (!guildAllJoined) {
            a.toast("Pehle bots guild me join karwao — 'Guild Join' dabao, " +
                "phir leader approval ke baad 'Verify Join'", false)
            return
        }
        Prefs.guildMode = mode
        updateModePills()
        runGuild(mode)
    }

    /** Guild Join / Verify Join — bots ko asli guild me daalta hai. */
    private fun joinGuild(verifyOnly: Boolean) {
        val uid = (mapInput?.text?.toString() ?: "").trim()
            .ifBlank { Prefs.guildUid }
        if (uid.isEmpty()) {
            a.toast("Pehle Guild UID daalo", false)
            mapInput?.requestFocus()
            return
        }
        Prefs.guildUid = uid
        val path = if (verifyOnly) "/api/guild/verify" else "/api/guild/join"
        val body = JSONObject()
        try {
            body.put("guild_uid", uid)
        } catch (e: Exception) {
        }
        a.toast(if (verifyOnly) "Guild membership verify ho rahi hai…" else "Bots guild me join ho rahe hain…")
        Api.post(path, body) { code, o ->
            if (o == null || code / 100 != 2) {
                a.toast(o?.let { Api.str(it, "message", "Join fail") } ?: "Join fail", false)
                return@post
            }
            val joined = o.optInt("joined", 0)
            val total = o.optInt("total", 0)
            a.toast(Api.str(o, "message", "Guild join chalu") + " · " + joined + "/" + total)
            a.dispatchStatus()
        }
    }

    /** Guild Glory start/stop — groups of 4, guild UID bhejta hai. */
    private fun toggleRunGuild() = runGuild(Prefs.guildMode)

    private fun runGuild(mode: String) {
        val running = a.status?.optBoolean("running", false) ?: false
        if (running) {
            Api.post("/api/stop", JSONObject()) { code, o ->
                a.toast(if (o != null) Api.str(o, "message", "Stopped") else "Stop fail", code / 100 == 2)
            }
            return
        }
        val input = mapInput
        val guildUid = (input?.text?.toString() ?: "").trim()
        if (guildUid.isEmpty()) {
            a.toast("Pehle Guild UID daalo", false)
            input?.requestFocus()
            return
        }
        val modeSel = mode
        Prefs.guildUid = guildUid

        val region = Prefs.region
        val want = Prefs.guildCount.coerceAtLeast(2)
        val pool = ArrayList<String>()
        for (i in 0 until a.accounts.length()) {
            val o = a.accounts.optJSONObject(i) ?: continue
            if (o.optString("status", "") == "banned") continue
            if (region != "ALL" && Fmt.region(o) != region) continue
            pool.add(o.optString("uid", ""))
            if (pool.size >= want) break
        }
        if (pool.isEmpty()) {
            a.toast("Is server (" + Fmt.regionName(region) + ") ka koi account nahi — pehle generate/import karo", false)
            return
        }
        if (pool.size < 2) {
            a.toast("Guild Glory ke liye kam se kam 2 accounts chahiye (group 4 ka hota hai)", false)
            return
        }
        val uids = JSONArray()
        for (u in pool) uids.put(u)

        val body = JSONObject()
        try {
            body.put("guild_uid", guildUid)
            body.put("mode", modeSel)
            body.put("auto_join", Prefs.guildAutoJoin)
            body.put("glory_boost", Prefs.guildBoost)
            body.put("squad_size", 4)
            body.put("max_squads", Prefs.guildMaxSquads.coerceIn(1, 4))
            body.put("max_matches", Math.max(1000, pool.size))
            body.put("rejoin_delay", 5)
            body.put("lifetime", 320)
            body.put("selected_uids", uids)
            body.put("region", if (region == "ALL") "" else region)
        } catch (e: Exception) { }

        runBtn?.isEnabled = false
        runBtn?.dim(true)
        Api.post("/api/start", body) { code, o ->
            runBtn?.isEnabled = true
            runBtn?.dim(false)
            val msg = if (o != null) Api.str(o, "message", "") else ""
            val ok = code / 100 == 2 && (o == null || o.optBoolean("ok", true))
            a.toast(msg.ifBlank { if (ok) "Guild Glory started" else "Start fail" }, ok)
            if (ok) a.toast(
                pool.size.toString() + " bots · Guild " + guildUid + " · " +
                    (if (mode == "BR_CLASSIC") "BR Classic" else "BR Ranked") + " start",
                true
            )
        }
    }

    private fun toggleFloat() {
        if (Floating.isShowing) {
            Floating.hide(a)
            a.toast("Floating window band ho gaya")
        } else if (!a.hasOverlay()) {
            a.requestOverlayPermission()
        } else {
            Floating.show(a)
            a.toast("Floating window on ho gaya")
        }
        refreshFloatBtn()
    }

    private fun refreshFloatBtn() {
        val on = Floating.isShowing
        floatBtn?.setLabel(if (on) "Stop Floating Window" else "Start Floating Window")
        floatBtn?.setGlyph(if (on) GlyphView.G.CLOSE else GlyphView.G.INFO)
    }

    private fun shortErr(raw: String): String {
        var t = raw.replace("\n", " ").replace("\r", " ").trim()
        t = t.replace(Regex("\\s+"), " ")
        if (t.length > 190) t = t.take(190) + "…"
        return t
    }

    private fun showLicense() {
        Api.get("/api/license") { code, o ->
            if (code == 200 && o != null) {
                val v = Api.str(o, "version", "6.0")
                var msg = "Rushi Mods v" + v
                val exp = Api.str(o, "expiry", "")
                if (exp.isNotEmpty()) msg += " · " + exp
                a.toast(msg)
                setVersion(v)
            } else {
                a.toast("License info nahi mili", false)
            }
        }
    }

    fun setVersion(v: String) {
        verPill?.text = "v" + v + " · native"
    }

    /* -------------------------------------------------------------- updates */

    override fun onStatus(o: JSONObject) {
        if (guild) {
            onStatusGuild(o)
            return
        }
        val counts = o.optJSONObject("id_counts")
        val total = o.optInt("account_count", a.accounts.length())
        val online = if (counts != null) counts.optInt("available", 0) + counts.optInt("in_match", 0) else 0
        val offline = Math.max(0, total - online)

        statTotal?.text = Fmt.num(total)
        statOnline?.text = Fmt.num(online)
        statOffline?.text = Fmt.num(offline)
        created?.text = Fmt.num(total)

        val running = o.optBoolean("running", false)
        uptime?.text = Fmt.clock(if (running) o.optInt("elapsed", 0) else 0)

        runPill?.text = if (running) "RUNNING" else "IDLE"
        runPill?.setTextColor(if (running) p.accent1 else p.muted)
        runPill?.background = UI.rounded(a, if (running) UI.alpha(p.accent1, 0.16f) else p.chip, 9f)

        runBtn?.setLabel(if (running) "Stop" else "Start")
        runBtn?.setGlyph(if (running) GlyphView.G.STOP else GlyphView.G.PLAY)
        runBtn?.style(if (running) "red" else "green")

        if (running && !wasRunning) a.toast("Match runner chalu hai — bots join kar rahe hain")
        if (!running && wasRunning) a.toast("Match runner band ho gaya")
        wasRunning = running
        refreshFloatBtn()
    }

    private fun onStatusGuild(o: JSONObject) {
        val g = o.optJSONObject("guild")
        val total = o.optInt("account_count", a.accounts.length())
        val counts = o.optJSONObject("id_counts")
        val on = if (counts != null)
            counts.optInt("available", 0) + counts.optInt("in_match", 0) +
                counts.optInt("online", 0) + counts.optInt("team", 0)
        else g?.optInt("alive", 0) ?: 0

        statGlory?.text = Fmt.num(g?.optInt("total_glory", 0) ?: 0)
        statGroups?.text = Fmt.num(g?.optInt("groups", 0) ?: 0)
        statOnline?.text = Fmt.num(on)
        created?.text = Fmt.num(total)
        guildGroupsMini?.text = Fmt.num(g?.optInt("groups", 0) ?: 0)
        guildStarted?.text = Fmt.num(g?.optInt("matches_started", 0) ?: 0)
        guildDone?.text = Fmt.num(g?.optInt("matches_done", 0) ?: 0)

        val running = o.optBoolean("running", false)
        uptime?.text = Fmt.clock(if (running) o.optInt("elapsed", 0) else 0)
        val gd = o.optString("guild_uid", "").ifBlank { Prefs.guildUid }
        guildStartRow?.visibility = if (running) View.GONE else View.VISIBLE
        runBtn?.visibility = if (running) View.VISIBLE else View.GONE

        /* ---- guild join progress + Start gate ---- */
        val gj = g?.optJSONObject("guild_join")
        val jTotal = gj?.optInt("total", 0) ?: 0
        val jJoined = gj?.optInt("joined", 0) ?: 0
        val jPending = gj?.optInt("pending", 0) ?: 0
        val jFail = gj?.optInt("failed", 0) ?: 0
        guildAllJoined = (gj?.optBoolean("all_joined", false) == true) && jTotal > 0
        guildJoinTxt?.text = if (jTotal == 0)
            "Guild join 0/0 · pehle bots generate karo"
        else if (guildAllJoined)
            "✅ All " + jJoined + "/" + jTotal + " bots guild me joined · Start unlocked"
        else
            "Guild join " + jJoined + "/" + jTotal +
                (if (jPending > 0) " · " + jPending + " approval pending" else "") +
                (if (jFail > 0) " · " + jFail + " fail" else "") +
                " · Start locked"
        guildJoinTxt?.setTextColor(
            if (guildAllJoined) p.green else if (jTotal > 0) p.accent1 else p.dim
        )
        for (btn in listOf(guildRankedBtn, guildClassicBtn)) {
            val b = btn ?: continue
            b.alpha = if (guildAllJoined || running) 1f else 0.45f
        }
        guildInfo?.text = "Guild " + (if (gd.isBlank()) "-" else gd) +
            " · " + (g?.optString("mode_label", "").orEmpty().ifBlank {
                if (Prefs.guildMode == "BR_CLASSIC") "BR Classic" else "BR Ranked"
            }) +
            (if (g?.optBoolean("glory_boost", Prefs.guildBoost) == true) " · boost ON" else "") +
            " · " + (g?.optInt("squad_size", 4) ?: 4) + " per group · max " +
            (g?.optInt("max_squads", 4) ?: 4) + " squads · live " +
            (g?.optInt("live_matches", 0) ?: 0) +
            (if ((g?.optInt("matches_failed", 0) ?: 0) > 0)
                " · fail " + (g?.optInt("matches_failed", 0) ?: 0) else "")

        runPill?.text = if (running) "LIVE" else "IDLE"
        runPill?.setTextColor(if (running) p.accent2 else p.muted)
        runPill?.background = UI.rounded(a, if (running) UI.alpha(p.accent2, 0.16f) else p.chip, 9f)

        runBtn?.setLabel(if (running) "Stop" else "Start")
        runBtn?.setGlyph(if (running) GlyphView.G.STOP else GlyphView.G.PLAY)
        runBtn?.style(if (running) "red" else "green")

        if (running && !wasRunning) a.toast("Guild Glory chalu hai — squads matches khel rahe hain")
        if (!running && wasRunning) a.toast("Guild Glory band ho gaya")
        wasRunning = running
        refreshFloatBtn()
    }

    override fun onGen(o: JSONObject) {
        val running = o.optBoolean("running", false)
        val requested = o.optInt("requested", 0)
        val done = o.optInt("done", 0)
        val failed = o.optInt("failed", 0)

        if (running) {
            genCard?.visibility = View.VISIBLE
        } else if (wasGen) {
            genCard?.visibility = View.VISIBLE
            handler.postDelayed({
                if (!(a.gen?.optBoolean("running", false) ?: false)) {
                    genCard?.visibility = View.GONE
                }
            }, 3600)
        }

        val reason = o.optString("last_error", "").ifBlank { o.optString("error", "") }
        genErr?.text = if (reason.isBlank()) "" else "Reason: " + shortErr(reason)
        genErr?.visibility = if (reason.isBlank()) View.GONE else View.VISIBLE

        val pct = if (requested > 0) (done * 100 / requested).coerceIn(0, 100) else 0
        genBar?.percent = pct / 100f
        genPct?.text = pct.toString() + "%"
        genTitle?.text = if (running) "Generating accounts…" else "Generation ruk gayi"
        genSub?.text = if (running)
            done.toString() + " / " + requested + " ban gaye" + (if (failed > 0) " · " + failed + " fail" else "")
        else if (requested > 0) "Last run: " + done + " created"
        else "Engine idle hai"

        if (running && !wasGen) {
            genCard?.visibility = View.VISIBLE
            a.toast("Account generation start ho gayi")
        }
        if (!running && wasGen) {
            a.accs.refresh()
            Api.get("/api/status") { _, st -> if (st != null) { a.status = st; a.dispatchStatus() } }
        }
        if (!running && wasGen) {
            if (done > 0) {
                a.toast("Generation complete — " + done + " accounts")
            } else if (reason.isNotBlank()) {
                a.toast("Generate fail: " + shortErr(reason), false)
            } else {
                a.toast("Generation band ho gayi — koi account nahi bana", false)
            }
        }
        wasGen = running
        refreshFloatBtn()
    }

    override fun onAccounts(arr: JSONArray) {
        if (a.status == null) {
            statTotal?.text = Fmt.num(arr.length())
            created?.text = Fmt.num(arr.length())
        }
    }
}
