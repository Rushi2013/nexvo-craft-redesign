package com.rushiapp.guild

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.os.Build
import android.os.IBinder

/** Foreground service so Android does not kill the embedded Python engine. */
class NexvoKeepAliveService : Service() {

    private val channelId = "nexvo_engine"

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
                val ch = NotificationChannel(channelId, "Rushi Mods Engine", NotificationManager.IMPORTANCE_LOW)
                ch.description = "Keeps the bot engine running"
                nm.createNotificationChannel(ch)
            }
            val builder = buildNotificationBuilder()
            builder.setContentTitle("Rushi Mods")
                .setContentText("Engine chalu hai — bots background me chal rahe hain")
                .setSmallIcon(android.R.drawable.stat_sys_download_done)
                .setOngoing(true)
            startForeground(1001, builder.build())
        } catch (t: Throwable) {
            stopSelf()
        }
        return START_STICKY
    }

    @Suppress("DEPRECATION")
    private fun buildNotificationBuilder(): Notification.Builder =
        if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, channelId)
        else Notification.Builder(this)
}
