package a;

import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.PowerManager;
import android.provider.MediaStore;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.widget.LinearLayout;
import com.rushiapp.guild.MainActivity;
import org.json.JSONObject;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/* JADX INFO: loaded from: classes.dex */
public final class n {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ MainActivity f10a;

    public n(MainActivity mainActivity) {
        this.f10a = mainActivity;
    }

    @JavascriptInterface
    public void retry() {
        try {
            this.f10a.retryBoot();
        } catch (Throwable unused) {
        }
    }

    @JavascriptInterface
    public boolean hasOverlay() {
        MainActivity mainActivity = this.f10a;
        if (mainActivity.securityOk()) {
            try {
                return Settings.canDrawOverlays(mainActivity);
            } catch (Throwable unused) {
                return false;
            }
        }
        mainActivity.triggerTamper();
        return false;
    }

    @JavascriptInterface
    public boolean isFloating() {
        return this.f10a.floatOn;
    }

    @JavascriptInterface
    public void reportState(String str) {
        try {
            JSONObject jSONObject = new JSONObject(str);
            this.f10a.stRunning = jSONObject.optBoolean("running", false);
            this.f10a.stGenerating = jSONObject.optBoolean("generating", false);
            this.f10a.stJoined = jSONObject.optInt("joined", 0);
            this.f10a.stAccounts = jSONObject.optInt("accounts", 0);
            this.f10a.stAvailable = jSONObject.optInt("available", 0);
            this.f10a.stInMatch = jSONObject.optInt("inMatch", 0);
            MainActivity mainActivity = this.f10a;
            mainActivity.stOnline = jSONObject.optInt("online", mainActivity.stAvailable);
            this.f10a.hasStateReport = true;
            try {
                int i = this.f10a.stInMatch;
                int i2 = this.f10a.stOnline;
                int i3 = this.f10a.stAccounts;
                boolean z = this.f10a.stRunning;
                q.g = Math.max(0, i);
                q.h = Math.max(0, i2);
                q.i = Math.max(0, i3);
                q.j = z;
                LinearLayout linearLayout = q.f12a;
                if (linearLayout != null) {
                    linearLayout.post(new o());
                }
            } catch (Throwable unused) {
            }
            this.f10a.startHeartbeat();
        } catch (Throwable unused2) {
        }
    }

    @JavascriptInterface
    public void requestOverlay() {
        MainActivity mainActivity = this.f10a;
        if (mainActivity.securityOk()) {
            mainActivity.uiHandler.post(new c(8, this));
        } else {
            mainActivity.triggerTamper();
        }
    }

    @JavascriptInterface
    public void setFloating(boolean z) {
        MainActivity mainActivity = this.f10a;
        if (mainActivity.securityOk()) {
            mainActivity.uiHandler.post(new m(this, z));
        } else {
            mainActivity.triggerTamper();
        }
    }

    @JavascriptInterface
    public String saveFile(String str, String str2) {
        String safe = String.valueOf(str == null ? "nexvo_accounts.json" : str).replaceAll("[^A-Za-z0-9._-]", "_");
        if (!safe.toLowerCase().endsWith(".json")) {
            safe = safe + ".json";
        }
        byte[] bytes = String.valueOf(str2 == null ? "" : str2).getBytes(StandardCharsets.UTF_8);
        MainActivity mainActivity = this.f10a;
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues contentValues = new ContentValues();
                contentValues.put(MediaStore.Downloads.DISPLAY_NAME, safe);
                contentValues.put(MediaStore.Downloads.MIME_TYPE, "application/json");
                contentValues.put(MediaStore.Downloads.IS_PENDING, 1);
                Uri insert = mainActivity.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, contentValues);
                if (insert == null) {
                    return "Save fail: Downloads folder nahi mila";
                }
                OutputStream openOutputStream = mainActivity.getContentResolver().openOutputStream(insert);
                if (openOutputStream == null) {
                    return "Save fail: file open nahi hui";
                }
                try {
                    openOutputStream.write(bytes);
                } finally {
                    try {
                        openOutputStream.close();
                    } catch (Throwable unused) {
                    }
                }
                ContentValues contentValues2 = new ContentValues();
                contentValues2.put(MediaStore.Downloads.IS_PENDING, 0);
                mainActivity.getContentResolver().update(insert, contentValues2, null, null);
                return "Saved: Download/" + safe;
            }
            File file = new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "NexvoMods");
            if (!file.exists()) {
                file.mkdirs();
            }
            FileOutputStream fileOutputStream = new FileOutputStream(new File(file, safe));
            try {
                fileOutputStream.write(bytes);
            } finally {
                try {
                    fileOutputStream.close();
                } catch (Throwable unused2) {
                }
            }
            return "Saved: Download/NexvoMods/" + safe;
        } catch (Throwable th) {
            try {
                File externalFilesDir = mainActivity.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                if (externalFilesDir == null) {
                    return "Save fail: " + th.getClass().getSimpleName();
                }
                if (!externalFilesDir.exists()) {
                    externalFilesDir.mkdirs();
                }
                File file2 = new File(externalFilesDir, safe);
                FileOutputStream fileOutputStream2 = new FileOutputStream(file2);
                try {
                    fileOutputStream2.write(bytes);
                } finally {
                    try {
                        fileOutputStream2.close();
                    } catch (Throwable unused3) {
                    }
                }
                return "Saved: " + file2.getAbsolutePath();
            } catch (Throwable th2) {
                return "Save fail: " + th2.getClass().getSimpleName();
            }
        }
    }

    @JavascriptInterface
    public boolean hasNotificationPermission() {
        MainActivity mainActivity = this.f10a;
        try {
            if (Build.VERSION.SDK_INT < 33) {
                return true;
            }
            return mainActivity.checkSelfPermission("android.permission.POST_NOTIFICATIONS") == 0;
        } catch (Throwable unused) {
            return false;
        }
    }

    @JavascriptInterface
    public void requestNotification() {
        MainActivity mainActivity = this.f10a;
        try {
            if (Build.VERSION.SDK_INT >= 33 && mainActivity.checkSelfPermission("android.permission.POST_NOTIFICATIONS") != 0) {
                mainActivity.requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 4242);
            }
        } catch (Throwable unused) {
        }
    }

    @JavascriptInterface
    public boolean isIgnoringBatteryOptimizations() {
        MainActivity mainActivity = this.f10a;
        try {
            PowerManager powerManager = (PowerManager) mainActivity.getSystemService(Context.POWER_SERVICE);
            return powerManager != null && powerManager.isIgnoringBatteryOptimizations(mainActivity.getPackageName());
        } catch (Throwable unused) {
            return false;
        }
    }

    @JavascriptInterface
    public void requestBattery() {
        MainActivity mainActivity = this.f10a;
        try {
            Intent intent = new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            mainActivity.startActivity(intent);
        } catch (Throwable unused) {
        }
    }
}
