package a;

import android.app.Notification;
import android.app.NotificationChannel;
import com.nexvo.craftland.NexvoKeepAliveService;

/* JADX INFO: loaded from: classes.dex */
public abstract /* synthetic */ class b {
    public static /* synthetic */ Notification.Builder a(NexvoKeepAliveService nexvoKeepAliveService) {
        return new Notification.Builder(nexvoKeepAliveService, "nexvo_alive");
    }

    public static /* synthetic */ NotificationChannel b() {
        return new NotificationChannel("nexvo_alive", "Nexvo Mods", 2);
    }
}
