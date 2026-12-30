package com.rushiapp.guild

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import java.io.File
import java.io.FileOutputStream

object Files {

    /** Writes the JSON into the public Downloads folder (MediaStore on 29+). */
    fun saveJson(ctx: Context, rawName: String, content: String): String {
        val safe = (if (rawName.isBlank()) "nexvo_accounts" else rawName)
            .replace(Regex("[^A-Za-z0-9._-]"), "_")
            .let { if (it.lowercase().endsWith(".json")) it else "$it.json" }
        val bytes = content.toByteArray(Charsets.UTF_8)
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                val values = ContentValues()
                values.put(MediaStore.Downloads.DISPLAY_NAME, safe)
                values.put(MediaStore.Downloads.MIME_TYPE, "application/json")
                values.put(MediaStore.Downloads.IS_PENDING, 1)
                val uri = ctx.contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                    ?: return "Save fail: Downloads nahi mila"
                ctx.contentResolver.openOutputStream(uri)?.use { it.write(bytes) }
                    ?: return "Save fail: file open nahi hui"
                val done = ContentValues()
                done.put(MediaStore.Downloads.IS_PENDING, 0)
                ctx.contentResolver.update(uri, done, null, null)
                return "Saved: Download/" + safe
            }
            val dir = File(
                Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS),
                "RushiMods"
            )
            if (!dir.exists()) dir.mkdirs()
            val out = File(dir, safe)
            FileOutputStream(out).use { it.write(bytes) }
            return "Saved: Download/RushiMods/" + safe
        } catch (t: Throwable) {
            return try {
                val dir = ctx.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: return "Save fail: " + t.message
                if (!dir.exists()) dir.mkdirs()
                val out = File(dir, safe)
                FileOutputStream(out).use { it.write(bytes) }
                "Saved: " + out.absolutePath
            } catch (t2: Throwable) {
                "Save fail: " + t2.message
            }
        }
    }

    fun readText(ctx: Context, uri: Uri): String {
        return try {
            ctx.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() } ?: ""
        } catch (t: Throwable) {
            ""
        }
    }
}
