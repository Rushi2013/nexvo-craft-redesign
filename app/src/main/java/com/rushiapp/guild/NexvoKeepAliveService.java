package com.rushiapp.guild;

import a.b;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;

/* JADX INFO: loaded from: classes.dex */
public class NexvoKeepAliveService extends Service {
    public final Notification a() {
        NotificationManager notificationManager = (NotificationManager) getSystemService("notification");
        if (notificationManager != null && Build.VERSION.SDK_INT >= 26) {
            NotificationChannel notificationChannelB = b.b();
            notificationChannelB.setDescription("Nexvo Mods background service");
            notificationManager.createNotificationChannel(notificationChannelB);
        }
        Intent intent = new Intent(this, (Class<?>) MainActivity.class);
        intent.addFlags(805306368);
        int i = Build.VERSION.SDK_INT;
        PendingIntent activity = PendingIntent.getActivity(this, 0, intent, 201326592);
        Notification.Builder builderA = i >= 26 ? b.a(this) : new Notification.Builder(this);
        builderA.setSmallIcon(android.R.drawable.stat_notify_more).setContentTitle("NEXVO MODS").setContentText("CraftLand control running — tap to open").setOngoing(true).setContentIntent(activity);
        return builderA.build();
    }

    @Override // android.app.Service
    public final IBinder onBind(Intent intent) {
        return null;
    }

    @Override // android.app.Service
    public final int onStartCommand(Intent intent, int i, int i2) {
        /*
         * IMPORTANT: if startForeground() fails we must stop ourselves. Returning without it
         * makes Android throw RemoteServiceException ("did not then call Service.startForeground")
         * and kill the whole process — that is the "app keeps stopping" popup.
         */
        try {
            startForeground(7701, a());
            return 1;
        } catch (Throwable unused) {
            try {
                stopSelf();
            } catch (Throwable ignored) {
            }
            return 2;
        }
    }
}
