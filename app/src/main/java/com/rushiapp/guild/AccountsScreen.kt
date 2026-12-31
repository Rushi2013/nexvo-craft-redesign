package com.rushiapp.guild

import android.app.Activity
import android.content.Intent
import android.graphics.Typeface
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject

class AccountsScreen(a: MainActivity) : Screen(a) {

    private var listBox: LinearLayout? = null
    private var pageInfo: TextView? = null
    private var countPill: TextView? = null
    private var prevBtn: LinearLayout? = null
    private var nextBtn: LinearLayout? = null
    private var search: EditText? = null

    private var page = 1
    private var query = ""
    private var data: JSONArray = JSONArray()

    private var importTarget: JSONArray? = null
    private var exportDialog: android.app.Dialog? = null
    private var importDialog: android.app.Dialog? = null

    /* ----------------------------------------------------------------- build */

    override fun build(): View {
        val c = a
        val scroll = UI.scroll(c)
        val body = UI.pageBody(c, p)
        scroll.addView(body)

        val head = UI.row(c)
        head.addView(UI.text(c, "Accounts", 22f, p.text, true),
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        countPill = UI.pill(c, "0", p.accent1, UI.alpha(p.accent1, 0.16f))
        head.addView(countPill)
        body.addView(head)
        body.addView(UI.text(c, "Har account ko alag se start / stop karo", 11f, p.muted))
        body.addView(UI.gap(c, 12f))
        body.addView(UI.sectionBar(c, p, Prefs.section) { mode -> a.switchSection(mode) })
        body.addView(UI.gap(c, 14f))

        val tools = UI.row(c)
        val searchInput = UI.input(c, p, "UID / name search karo…")
        searchInput.typeface = Typeface.create("sans-serif", Typeface.NORMAL)
        searchInput.setOnFocusChangeListener { _, _ -> }
        searchInput.addTextChangedListener(object : android.text.TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, st: Int, en: Int, af: Int) { }
            override fun onTextChanged(s: CharSequence?, st: Int, en: Int, af: Int) { }
            override fun afterTextChanged(s: android.text.Editable?) {
                query = s?.toString()?.trim() ?: ""
                page = 1
                render()
            }
        })
        tools.addView(searchInput, LinearLayout.LayoutParams(0, c.dp(48f), 1f))
        search = searchInput
        body.addView(tools)
        body.addView(UI.gap(c, 10f))

        val actions = UI.row(c)
        val exportBtn = smallBtn("Export JSON", GlyphView.G.DOWNLOAD, p.accent1) { openExport() }
        val importBtn = smallBtn("Import JSON", GlyphView.G.UPLOAD, p.accent2) { openImport() }
        val lp1 = LinearLayout.LayoutParams(0, c.dp(44f), 1f)
        lp1.rightMargin = c.dp(8f)
        actions.addView(exportBtn, lp1)
        actions.addView(importBtn, LinearLayout.LayoutParams(0, c.dp(44f), 1f))
        body.addView(actions)
        body.addView(UI.gap(c, 14f))

        val box = LinearLayout(c)
        box.orientation = LinearLayout.VERTICAL
        body.addView(box)
        listBox = box

        body.addView(UI.gap(c, 8f))
        val pager = UI.row(c)
        prevBtn = smallBtn("Prev", GlyphView.G.CHEVRON, p.muted) { prevPage() }
        nextBtn = smallBtn("Next", GlyphView.G.CHEVRON, p.muted) { nextPage() }
        val pp = LinearLayout.LayoutParams(c.dp(92f), c.dp(42f))
        pager.addView(prevBtn, pp)
        pageInfo = UI.text(c, "Page 1 of 1", 11.5f, p.muted, true)
        pageInfo?.gravity = Gravity.CENTER
        pager.addView(pageInfo, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        pager.addView(nextBtn, LinearLayout.LayoutParams(c.dp(92f), c.dp(42f)))
        body.addView(pager)

        render()
        return scroll
    }

    private fun smallBtn(label: String, g: GlyphView.G, color: Int, onClick: () -> Unit): LinearLayout {
        val c = a
        val box = LinearLayout(c)
        box.orientation = LinearLayout.HORIZONTAL
        box.gravity = Gravity.CENTER
        box.background = UI.rounded(c, UI.alpha(color, 0.14f), 12f, UI.alpha(color, 0.45f), 1f)
        box.isClickable = true
        box.setOnClickListener { onClick() }
        val glyph = GlyphView(c)
        glyph.set(g, color)
        val gs = c.dp(15f)
        glyph.layoutParams = LinearLayout.LayoutParams(gs, gs)
        box.addView(glyph)
        val t = UI.text(c, label, 12f, color, true)
        val lp = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        lp.leftMargin = c.dp(6f)
        box.addView(t, lp)
        return box
    }

    /* ---------------------------------------------------------------- render */

    private fun filtered(): List<JSONObject> {
        val out = ArrayList<JSONObject>()
        for (i in 0 until data.length()) {
            val o = data.optJSONObject(i) ?: continue
            if (query.isEmpty()) {
                out.add(o)
                continue
            }
            val q = query.lowercase()
            val hay = (o.optString("uid", "") + " " + o.optString("ingame_name", "") + " " +
                o.optString("ingame_uid", "") + " " + o.optString("nickname", "")).lowercase()
            if (hay.contains(q)) out.add(o)
        }
        return out
    }

    fun render() {
        val c = a
        val box = listBox ?: return
        box.removeAllViews()
        val list = filtered()
        val per = Prefs.perPage.coerceAtLeast(5)
        val pages = Math.max(1, (list.size + per - 1) / per)
        if (page > pages) page = pages
        if (page < 1) page = 1

        countPill?.text = Fmt.num(data.length())
        pageInfo?.text = "Page " + page + " of " + pages

        if (list.isEmpty()) {
            val empty = LinearLayout(c)
            empty.orientation = LinearLayout.VERTICAL
            empty.gravity = Gravity.CENTER
            empty.background = UI.rounded(c, p.card, 18f, p.stroke, 1f)
            empty.setPadding(c.dp(18f), c.dp(28f), c.dp(18f), c.dp(28f))
            val g = GlyphView(c)
            g.set(GlyphView.G.USERS, p.dim)
            val gs = c.dp(42f)
            val glp = LinearLayout.LayoutParams(gs, gs)
            glp.gravity = Gravity.CENTER
            empty.addView(g, glp)
            empty.addView(UI.gap(c, 10f))
            val t = UI.text(
                c,
                if (data.length() == 0) "Abhi koi account nahi hai\nHome se Generate Accounts dabao"
                else "Koi account match nahi hua",
                12.5f, p.muted
            )
            t.gravity = Gravity.CENTER
            t.setLineSpacing(c.dp(4f).toFloat(), 1f)
            empty.addView(t)
            box.addView(empty)
            return
        }

        val start = (page - 1) * per
        val end = Math.min(start + per, list.size)
        for (i in start until end) {
            box.addView(accountCard(list[i]))
        }
    }

    private fun accountCard(o: JSONObject): View {
        val c = a
        val uid = o.optString("uid", "")
        val name = o.optString("ingame_name", "").ifBlank { o.optString("nickname", "") }
            .ifBlank { "Account " + uid.takeLast(4) }
        val status = o.optString("status", "")
        val guildMode = Prefs.isGuild()
        val banned = o.optBoolean("banned", false) || status == "banned"
        val online = !banned && (status == "available" || status == "in_match" ||
            status == "online" || status == "team")
        val busy = status == "in_match"
        val region = Fmt.region(o)
        val statusText = when (status) {
            "in_match" -> "IN MATCH"
            "team" -> "TEAM"
            "online" -> "ONLINE"
            "offline" -> "OFFLINE"
            "banned" -> "BANNED"
            "available" -> "ONLINE"
            "off" -> "OFFLINE"
            else -> status.uppercase().ifBlank { "OFFLINE" }
        }

        val card = LinearLayout(c)
        card.orientation = LinearLayout.HORIZONTAL
        card.gravity = Gravity.CENTER_VERTICAL
        card.background = UI.rounded(c, p.card, 16f, p.stroke, 1f)
        card.setPadding(c.dp(12f), c.dp(12f), c.dp(12f), c.dp(12f))
        val clp = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        )
        clp.bottomMargin = c.dp(10f)
        card.layoutParams = clp

        val avatar = TextView(c)
        val letter = if (name.isNotEmpty()) name.substring(0, 1).uppercase() else "A"
        avatar.text = letter
        avatar.textSize = 16f
        avatar.typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
        avatar.setTextColor(if (online) p.onAccent else p.text)
        avatar.gravity = Gravity.CENTER
        avatar.background = UI.rounded(
            c, if (online) p.accent1 else p.chip, 22f, if (online) 0 else p.stroke, 1f
        )
        val alp = LinearLayout.LayoutParams(c.dp(42f), c.dp(42f))
        alp.rightMargin = c.dp(10f)
        card.addView(avatar, alp)

        val mid = UI.column(c)
        mid.addView(UI.text(c, name, 13.5f, p.text, true))
        val stateColor = when {
            banned -> p.red
            status == "in_match" -> p.accent2
            online -> p.green
            else -> p.dim
        }
        val sub = UI.text(
            c,
            (if (banned) "⛔ " else if (online) "● " else "○ ") + statusText +
                "  ·  " + region + "  ·  UID " + uid.takeLast(8),
            10.5f,
            stateColor
        )
        mid.addView(sub)
        mid.addView(UI.gap(c, 4f))

        // In-game UID = wahi UID jo game ke "Add Friend" search me daalne par
        // bot ka profile aata hai. Tap karke copy ho jaati hai.
        val inGameUid = (o.optString("ingame_uid", "").ifBlank { o.optString("nickname", "") })
            .ifBlank { o.optString("game_uid", "") }
            .ifBlank { o.optString("account_id", "") }
        if (inGameUid.isNotBlank()) {
            val ul = UI.text(c, "🎮 In-game UID " + inGameUid + "  ·  tap to copy",
                10f, p.accent1, true)
            ul.isClickable = true
            ul.setOnClickListener {
                try {
                    val cm = a.getSystemService(android.content.Context.CLIPBOARD_SERVICE)
                        as android.content.ClipboardManager
                    cm.setPrimaryClip(android.content.ClipData.newPlainText("UID", inGameUid))
                    a.toast("In-game UID copy: " + inGameUid)
                } catch (e: Exception) {
                    a.toast("Copy fail", false)
                }
            }
            mid.addView(ul)
        }

        if (guildMode) {
            val honour = if (o.has("honour_score") && !o.isNull("honour_score"))
                o.optInt("honour_score", 0).toString() else "—"
            val glory = o.optInt("glory", 0)
            val matches = o.optInt("matches_done", 0)
            val play = Fmt.dur(o.optInt("playing_seconds", 0))
            val squad = o.optInt("squad", 0)
            mid.addView(UI.text(
                c,
                "Honour " + honour + "  ·  Glory +" + glory + "  ·  " + matches + " matches",
                9.5f, p.dim
            ))
            val gs = o.optString("guild_state", "none")
            val guildTag = when (gs) {
                "joined" -> "GUILD JOINED"
                "requested" -> "GUILD REQUEST PENDING"
                "failed" -> "GUILD JOIN FAIL"
                else -> "NO GUILD REQUEST"
            }
            mid.addView(UI.text(
                c,
                "Played " + play + "  ·  " + (if (squad > 0) "Group " + squad else "No group") +
                    "  ·  " + (if (banned) "BANNED" else "ACTIVE"),
                9.5f, if (banned) p.red else p.dim
            ))
            val gname = o.optString("guild_name", "")
            if (gname.isNotBlank() && gs == "joined") {
                mid.addView(UI.text(c, "🛡 Guild  " + gname, 10f, p.accent1, true))
            } else if (gname.isNotBlank()) {
                mid.addView(UI.text(c, "🛡 Guild  " + gname, 10f, p.muted))
            }
            mid.addView(UI.text(c, guildTag, 9.5f,
                when (gs) {
                    "joined" -> p.green
                    "requested" -> p.accent1
                    "failed" -> p.red
                    else -> p.dim
                }))
        } else {
            val joined = o.optInt("joined", 0)
            mid.addView(UI.text(c, "Joined " + joined + "  ·  " + status, 9.5f, p.dim))
        }
        card.addView(mid, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        val actions = UI.column(c)
        val toggle = smallBtn(
            if (busy) "Stop" else "Start",
            if (busy) GlyphView.G.STOP else GlyphView.G.PLAY,
            if (busy) p.red else p.green
        ) { accountToggle(uid, busy, o) }
        actions.addView(toggle, LinearLayout.LayoutParams(c.dp(78f), c.dp(34f)))
        actions.addView(UI.gap(c, 6f))
        val del = smallBtn("Del", GlyphView.G.TRASH, p.red) { confirmDelete(uid) }
        actions.addView(del, LinearLayout.LayoutParams(c.dp(78f), c.dp(34f)))
        card.addView(actions)
        return card
    }

    /* --------------------------------------------------------------- actions */

    private fun accountToggle(uid: String, busy: Boolean, o: JSONObject) {
        if (uid.isEmpty()) return
        if (busy) {
            Api.post("/api/account/stop", JSONObject().put("uid", uid)) { code, res ->
                a.toast(if (res != null) Api.str(res, "message", "Stop") else "Stop fail", code / 100 == 2)
                refresh()
            }
            return
        }
        val code = Prefs.mapCode.ifBlank { "" }
        if (code.isEmpty()) {
            a.toast("Pehle Home me Free Fire map code daalo", false)
            return
        }
        val body = JSONObject()
        try {
            body.put("uid", uid)
            body.put("map_code", code)
            body.put("max_matches", 1000)
            body.put("rejoin_delay", 320)
            body.put("lifetime", 320)
            body.put("region", Fmt.region(o))
        } catch (e: Exception) { }
        Api.post("/api/account/start", body) { c2, res ->
            a.toast(if (res != null) Api.str(res, "message", "Start") else "Start fail", c2 / 100 == 2)
            refresh()
        }
    }

    private fun confirmDelete(uid: String) {
        android.app.AlertDialog.Builder(a)
            .setTitle("Account delete?")
            .setMessage(uid + "\n\nYe account pool se hat jayega.")
            .setPositiveButton("Delete") { _, _ ->
                Api.post("/api/account/delete", JSONObject().put("uid", uid)) { code, res ->
                    a.toast(if (res != null) Api.str(res, "message", "Delete") else "Delete fail", code / 100 == 2)
                    refresh()
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun prevPage() {
        if (page > 1) {
            page--
            render()
        }
    }

    private fun nextPage() {
        page++
        render()
    }

    fun refresh() {
        Api.get("/api/accounts") { code, o ->
            if (code == 200 && o != null) {
                data = Api.arr(o, "accounts")
                render()
            }
        }
    }

    override fun onAccounts(arr: JSONArray) {
        data = arr
        render()
    }

    /* ---------------------------------------------------------- export/import */

    private fun openExport() {
        val c = a
        val body = UI.column(c)
        body.addView(UI.text(c, data.length().toString() + " accounts export honge", 12f, p.muted))
        body.addView(UI.gap(c, 10f))
        body.addView(UI.label(c, "File name", p))
        body.addView(UI.gap(c, 6f))
        val nameIn = UI.input(c, p, "my_accounts", "my_accounts")
        nameIn.typeface = Typeface.create("sans-serif", Typeface.NORMAL)
        body.addView(nameIn)
        body.addView(UI.gap(c, 14f))
        val save = PillButton(c, p)
        save.setLabel("Save JSON")
        save.setGlyph(GlyphView.G.DOWNLOAD)
        body.addView(save)

        val d = UI.sheet(a, p, "Export JSON", body)
        save.setOnClickListener {
            save.isEnabled = false
            Api.get("/api/accounts/export") { code, o ->
                save.isEnabled = true
                if (code != 200 || o == null) {
                    a.toast("Export fail", false)
                    return@get
                }
                val arr = Api.arr(o, "accounts")
                if (arr.length() == 0) {
                    a.toast("Export ke liye koi account nahi", false)
                    return@get
                }
                val name = nameIn.text.toString().trim().ifBlank { "my_accounts" }
                val msg = Files.saveJson(a, name, arr.toString(2))
                a.toast(msg, msg.startsWith("Saved"))
                if (msg.startsWith("Saved")) d.dismiss()
            }
        }
        exportDialog = d
        d.show()
    }

    private fun openImport() {
        val c = a
        val body = UI.column(c)
        body.addView(UI.text(c, "accounts.json file choose karo (UID + password list)", 12f, p.muted))
        body.addView(UI.gap(c, 12f))
        val chip = LinearLayout(c)
        chip.orientation = LinearLayout.VERTICAL
        chip.gravity = Gravity.CENTER
        chip.background = UI.rounded(c, p.card2, 16f, p.stroke, 1f)
        chip.setPadding(c.dp(14f), c.dp(22f), c.dp(14f), c.dp(22f))
        val g = GlyphView(c)
        g.set(GlyphView.G.UPLOAD, p.accent1)
        val gs = c.dp(30f)
        chirpAdd(chip, g, gs)
        val info = UI.text(c, "Tap karke koi bhi .json file choose karo", 12f, p.muted)
        info.gravity = Gravity.CENTER
        chip.addView(info)
        chip.isClickable = true
        chip.setOnClickListener { pickFile() }
        body.addView(chip)
        body.addView(UI.gap(c, 10f))

        val pasteBtn = PillButton(c, p)
        pasteBtn.style("ghost")
        pasteBtn.setLabel("JSON clipboard se paste karo")
        pasteBtn.setGlyph(GlyphView.G.COPY)
        pasteBtn.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, c.dp(46f)
        )
        pasteBtn.setOnClickListener {
            try {
                val cm = c.getSystemService(android.content.Context.CLIPBOARD_SERVICE)
                    as android.content.ClipboardManager
                val clip = cm.primaryClip
                val txt = if (clip != null && clip.itemCount > 0)
                    clip.getItemAt(0).coerceToText(c).toString() else ""
                if (txt.isBlank()) {
                    a.toast("Clipboard khali hai", false)
                    return@setOnClickListener
                }
                applyParsed(ImportParser.parse(txt), "clipboard")
            } catch (e: Exception) {
                a.toast("Paste fail", false)
            }
        }
        body.addView(pasteBtn)
        body.addView(UI.gap(c, 14f))
        val confirm = PillButton(c, p)
        confirm.setLabel("Import Accounts")
        confirm.setGlyph(GlyphView.G.CHECK)
        confirm.isEnabled = false
        confirm.dim(true)
        body.addView(confirm)

        val d = UI.sheet(a, p, "Import JSON", body)
        confirm.setOnClickListener {
            val arr = importTarget
            if (arr == null || arr.length() == 0) {
                a.toast("Pehle file choose karo", false)
                return@setOnClickListener
            }
            confirm.isEnabled = false
            confirm.dim(true)
            val payload = JSONObject()
            try {
                payload.put("accounts", arr)
                payload.put("manual", true)
            } catch (e: Exception) { }
            Api.post("/api/accounts", payload) { code, o ->
                confirm.isEnabled = true
                confirm.dim(false)
                if (code / 100 == 2 && o != null) {
                    val added = o.optInt("added", 0)
                    val dup = o.optInt("skipped_duplicates", 0)
                    val ban = o.optInt("skipped_banned", 0)
                    val total = o.optInt("count", 0)
                    if (added > 0) {
                        a.toast(added.toString() + " accounts import ho gaye · total " + total +
                            (if (dup > 0) " · " + dup + " duplicate" else ""), true)
                        d.dismiss()
                        importTarget = null
                    } else {
                        a.toast("Kuch add nahi hua" +
                            (if (dup > 0) " · " + dup + " duplicate" else "") +
                            (if (ban > 0) " · " + ban + " banned" else ""), false)
                    }
                    refresh()
                } else {
                    a.toast("Import fail", false)
                }
            }
        }
        importDialog = d
        d.show()
    }

    private fun chirpAdd(parent: LinearLayout, g: View, size: Int) {
        val lp = LinearLayout.LayoutParams(size, size)
        lp.gravity = Gravity.CENTER
        lp.bottomMargin = a.dp(8f)
        parent.addView(g, lp)
    }

    private fun pickFile() {
        try {
            val i = Intent(Intent.ACTION_OPEN_DOCUMENT)
            i.addCategory(Intent.CATEGORY_OPENABLE)
            i.type = "*/*"
            a.startActivityForResult(i, REQ_PICK)
        } catch (e: Exception) {
            a.toast("File picker khul nahi paya", false)
        }
    }

    fun handleResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode != REQ_PICK || resultCode != Activity.RESULT_OK || data == null) return
        val uri = data.data ?: return
        val text = Files.readText(a, uri)
        if (text.isBlank()) {
            a.toast("File read nahi hui", false)
            return
        }
        applyParsed(ImportParser.parse(text), "file")
    }

    private fun applyParsed(parsed: JSONArray, from: String) {
        if (parsed.length() == 0) {
            a.toast("Is " + from + " me koi account nahi mila (uid + password chahiye)", false)
            return
        }
        importTarget = parsed
        var msg = parsed.length().toString() + " accounts mile — ab Import dabao"
        if (parsed.length() > 0) {
            val first = parsed.optJSONObject(0)
            val name = first?.optString("ingame_name", "") ?: ""
            if (name.isNotBlank()) msg += " (" + name + "…)"
        }
        a.toast(msg)
    }

    companion object {
        const val REQ_PICK = 4321
    }
}


/** Any .json / .txt file se accounts nikalta hai — flexible shapes. */
private class ImportParser {

    private val out = JSONArray()
    private val seen = HashSet<String>()

    companion object {
        fun parse(raw: String): JSONArray = ImportParser().run(raw)
    }

    private fun push(uidRaw: String?, pwdRaw: String?, extra: JSONObject?) {
        val uid = (uidRaw ?: "").trim()
        val pwd = (pwdRaw ?: "").trim()
        if (uid.isEmpty() || pwd.isEmpty()) return
        if (!seen.add(uid)) return
        val o = JSONObject()
        try {
            o.put("uid", uid)
            o.put("password", pwd)
            if (extra != null) {
                for (k in arrayOf("region", "ingame_name", "nickname", "account_id", "game_uid", "honour_score")) {
                    if (extra.has(k) && extra.optString(k, "").isNotBlank()) o.put(k, extra.get(k))
                }
            }
        } catch (e: Exception) { }
        out.put(o)
    }

    private fun fromString(txt: String) {
        val line = txt.trim()
        if (line.isEmpty()) return
        val parts = line.split(':', '|', ',', ';', '=', ' ')
            .map { it.trim() }.filter { it.isNotEmpty() }
        if (parts.size >= 2) push(parts[0], parts[1], null)
    }

    private fun fromArray(arr: JSONArray) {
        for (i in 0 until arr.length()) {
            val el = arr.opt(i)
            when (el) {
                is JSONObject -> fromObject(el, true)
                is String -> fromString(el)
            }
        }
    }

    private fun fromObject(o: JSONObject, nested: Boolean) {
        val uid = o.optString("uid").ifBlank { o.optString("user") }
            .ifBlank { o.optString("login_uid") }.ifBlank { o.optString("game_uid") }
            .ifBlank { o.optString("account") }
        val pwd = o.optString("password").ifBlank { o.optString("pass") }
            .ifBlank { o.optString("pwd") }.ifBlank { o.optString("passwd") }
        if (uid.isNotBlank() && pwd.isNotBlank()) {
            push(uid, pwd, o)
            return
        }
        if (nested) return
        val keys = listOf(
            "accounts", "data", "users", "items", "list", "records", "results",
            "fleet", "ids", "accounts_list"
        )
        for (k in keys) {
            val arr = o.optJSONArray(k)
            if (arr != null) {
                fromArray(arr)
                if (out.length() > 0) return
            }
        }
        val it = o.keys()
        while (it.hasNext()) {
            val k = it.next()
            if (k.startsWith("__")) continue
            when (val v = o.opt(k)) {
                is String -> fromString(k + ":" + v)
                is JSONObject -> {
                    val pw = v.optString("password").ifBlank { v.optString("pass") }
                        .ifBlank { v.optString("pwd") }
                    if (pw.isNotBlank()) push(k, pw, v) else fromObject(v, true)
                }
                is JSONArray -> fromArray(v)
            }
        }
    }

    fun run(raw: String): JSONArray {
        try {
            val trimmed = raw.trim().trimStart('\uFEFF')
            if (trimmed.isEmpty()) return out
            if (trimmed.startsWith("[")) {
                fromArray(JSONArray(trimmed))
                return out
            }
            if (trimmed.startsWith("{")) {
                fromObject(JSONObject(trimmed), false)
                if (out.length() > 0) return out
            }
        } catch (e: Exception) { }
        try {
            for (line in raw.split('\n')) fromString(line)
        } catch (e: Exception) { }
        return out
    }
}
