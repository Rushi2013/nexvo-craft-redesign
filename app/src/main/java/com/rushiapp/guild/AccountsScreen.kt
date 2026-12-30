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
        val online = status == "available" || status == "in_match"
        val busy = status == "in_match"
        val region = Fmt.region(o)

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
        val sub = UI.text(
            c,
            (if (online) "● Online" else "○ Offline") + "  ·  " + region + "  ·  UID " + uid.takeLast(8),
            10.5f,
            if (online) p.green else p.dim
        )
        mid.addView(sub)
        mid.addView(UI.gap(c, 4f))
        val joined = o.optInt("joined", 0)
        mid.addView(UI.text(c, "Joined " + joined + "  ·  " + status, 9.5f, p.dim))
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
        val info = UI.text(c, "Tap karke file choose karo", 12f, p.muted)
        info.gravity = Gravity.CENTER
        chip.addView(info)
        chip.isClickable = true
        chip.setOnClickListener { pickFile() }
        body.addView(chip)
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
                    val added = o.optInt("added", arr.length())
                    val dup = o.optInt("skipped_duplicates", 0)
                    a.toast(added.toString() + " accounts import ho gaye" +
                        (if (dup > 0) " · " + dup + " duplicate skip" else ""), true)
                    d.dismiss()
                    refresh()
                    importTarget = null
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
        val parsed = parseAccounts(text)
        if (parsed.length() == 0) {
            a.toast("File me koi account nahi mila", false)
            return
        }
        importTarget = parsed
        a.toast(parsed.length().toString() + " accounts file me mile — ab Import dabao")
    }

    private fun parseAccounts(raw: String): JSONArray {
        val out = JSONArray()
        try {
            val trimmed = raw.trim()
            if (trimmed.startsWith("[")) {
                val arr = JSONArray(trimmed)
                for (i in 0 until arr.length()) {
                    val o = arr.optJSONObject(i) ?: continue
                    if (o.optString("uid", "").isNotEmpty()) out.put(o)
                }
                return out
            }
            val root = JSONObject(trimmed)
            val keys = arrayOf("accounts", "data", "users", "fleet", "ids", "list")
            for (k in keys) {
                val arr = root.optJSONArray(k)
                if (arr != null) {
                    for (i in 0 until arr.length()) {
                        val o = arr.optJSONObject(i) ?: continue
                        if (o.optString("uid", "").isNotEmpty()) out.put(o)
                    }
                    if (out.length() > 0) return out
                }
            }
            if (root.has("uid")) {
                out.put(root)
                return out
            }
            val it = root.keys()
            while (it.hasNext()) {
                val k = it.next()
                if (k.startsWith("__")) continue
                val v = root.optString(k, "")
                if (v.isNotEmpty()) {
                    val o = JSONObject()
                    o.put("uid", k)
                    o.put("password", v)
                    out.put(o)
                }
            }
        } catch (e: Exception) { }
        return out
    }

    companion object {
        const val REQ_PICK = 4321
    }
}
