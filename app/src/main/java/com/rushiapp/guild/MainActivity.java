package com.rushiapp.guild;

import a.c;
import a.d;
import a.e;
import a.f;
import a.g;
import a.h;
import a.i;
import a.j;
import a.k;
import a.l;
import a.n;
import a.q;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.Signature;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.provider.Settings;
import android.util.Log;
import android.view.View;
import android.view.Window;
import android.webkit.ValueCallback;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.Random;
import java.util.TimeZone;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import org.json.JSONArray;
import org.json.JSONObject;

/* JADX INFO: loaded from: classes.dex */
public class MainActivity extends Activity {
    private static final String APP_CFG_URL = "https://nexvo-control-4x9q.web.zaka1.live/api/collections/nexvo_apps/records?perPage=50&sort=-updated&fields=app_key,expiry_date,expiry_title,expiry_msg,tg_link,button_text,lock,lock_title,lock_msg,announcement,active,updated";
    private static final String APP_KEY = "NEXVO-MODS-V58";
    private static final String APP_VERSION = "5.9";
    private static final String DEV_COLL_URL = "https://nexvo-control-4x9q.web.zaka1.live/api/collections/nexvo_devices/records";
    private static final String DEV_SEAL = ".nvx_seal";
    private static final String IMY_ENC = "j=:8il:nhn::i:c8?cmn8ociih98>hj9:cn>b>b8h?:n8obb=lh9jjbkj8>ijkm?";
    private static final int K_CHAT = 83;
    private static final int K_IMY = 91;
    private static final int K_SIG = 116;
    private static final int K_TOK = 90;
    private static final String REMOTE_CFG_URL = "https://nexvo-control-4x9q.web.zaka1.live/api/collections/nexvo_config/records?perPage=1&sort=-updated&fields=expiry_date,expiry_title,expiry_msg,tg_link,button_text,lock,lock_title,lock_msg,announcement,updated";
    private static final int REQ_BG = 102;
    private static final int REQ_FILE_CHOOSER = 1001;
    private static final int REQ_NOTIF = 101;
    private static final int REQ_OVERLAY_FLOAT = 104;
    private static final int REQ_OVERLAY_FLOW = 103;
    private static final String SIG_ENC = "\u0017AML\u0016DE\u0016BCF\u0012@LBDA\u0010B\u0015\u0010LC\u0015A\u0011\u0012F\u0015\u0017EME@CBMF\u0015MF\u0017\u0010L\u0017\u0017FA\u0015\u0010MBDEGLCB\u0012M\u0017AE@";
    private static final String TAG = "NexvoMods";
    /*
     * Build-verification switch.
     * STRICT_GUARD = true restores the original behaviour: the APK signature hash and the
     * assets/chaquopy/app.imy digest are verified, and an online licence config (expiry /
     * lock / pause) is required before the app starts.
     * STRICT_GUARD = false lets the app start without those checks (used for the CI debug
     * builds, which are signed with a throw-away debug keystore and ship no app.imy).
     */
    private static final boolean STRICT_GUARD = false;
    private static final String TG_CHAT_ENC = "kbcafbebkd";
    private static final String TG_LINK = "https://t.me/NexvoMods01";
    private static final String TG_TOKEN_ENC = "";
    /* JADX INFO: Access modifiers changed from: package-private */
    public Button blockBtn;
    public TextView blockDate;
    public TextView blockMsg;
    public TextView blockTitle;
    public LinearLayout blocker;
    public ValueCallback<Uri[]> filePathCallback;
    public SharedPreferences guardSp;
    public ProgressBar progressBar;
    public View splash;
    public TextView statusText;
    public WebView webView;
    public boolean bootStarted = false;
    public boolean floatOn = false;
    private boolean pendingFloatReq = false;
    public boolean tamperWatchOn = false;
    private String cfgExpiry = TG_TOKEN_ENC;
    private String cfgExpiryTitle = "LICENSE EXPIRED";
    private String cfgExpiryMsg = "Nexvo Mods subscription expired on {date}.\nContact @NexvoMods01 on Telegram to renew.";
    public String cfgTgLink = TG_LINK;
    public String cfgButtonText = "CONTACT @NEXVOMODS01";
    private boolean cfgLock = false;
    private String cfgLockTitle = "SERVICE PAUSED";
    private String cfgLockMsg = "Nexvo Mods is paused right now.\nJoin @NexvoMods01 on Telegram for updates.";
    private String cfgAnnounce = TG_TOKEN_ENC;
    public final Handler uiHandler = new Handler(Looper.getMainLooper());
    public volatile boolean pageLoaded = false;
    public int serverPort = 0;
    public String userId = TG_TOKEN_ENC;
    public long lastPingAt = 0;
    public volatile boolean alive = true;
    private volatile boolean hbStarted = false;
    public volatile boolean hasStateReport = false;
    public volatile boolean stRunning = false;
    public volatile boolean stGenerating = false;
    public volatile int stJoined = 0;
    public volatile int stAccounts = 0;
    public volatile int stAvailable = 0;
    public volatile int stInMatch = 0;
    public volatile int stOnline = 0;
    public boolean blockRetry = false;

    private void applyCfgObj(JSONObject jSONObject) {
        String strTrim = jSONObject.optString("expiry_date", TG_TOKEN_ENC).trim();
        if (strTrim.matches("\\d{4}-\\d{2}-\\d{2}")) {
            this.cfgExpiry = strTrim;
        }
        String strTrim2 = jSONObject.optString("expiry_title", TG_TOKEN_ENC).trim();
        if (!strTrim2.isEmpty()) {
            this.cfgExpiryTitle = strTrim2;
        }
        String strTrim3 = jSONObject.optString("expiry_msg", TG_TOKEN_ENC).trim();
        if (!strTrim3.isEmpty()) {
            this.cfgExpiryMsg = strTrim3;
        }
        String strTrim4 = jSONObject.optString("tg_link", TG_TOKEN_ENC).trim();
        if (strTrim4.startsWith("https://t.me/") || strTrim4.startsWith("http://t.me/")) {
            this.cfgTgLink = strTrim4;
        }
        String strTrim5 = jSONObject.optString("button_text", TG_TOKEN_ENC).trim();
        if (!strTrim5.isEmpty()) {
            this.cfgButtonText = strTrim5;
        }
        this.cfgLock = jSONObject.optBoolean("lock", false);
        String strTrim6 = jSONObject.optString("lock_title", TG_TOKEN_ENC).trim();
        if (!strTrim6.isEmpty()) {
            this.cfgLockTitle = strTrim6;
        }
        String strTrim7 = jSONObject.optString("lock_msg", TG_TOKEN_ENC).trim();
        if (!strTrim7.isEmpty()) {
            this.cfgLockMsg = strTrim7;
        }
        this.cfgAnnounce = jSONObject.optString("announcement", TG_TOKEN_ENC);
    }

    private void askBackgroundPermission() {
        try {
            PowerManager powerManager = (PowerManager) getSystemService("power");
            if (powerManager != null && !powerManager.isIgnoringBatteryOptimizations(getPackageName())) {
                Intent intent = new Intent("android.settings.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS");
                intent.setData(Uri.parse("package:" + getPackageName()));
                startActivityForResult(intent, REQ_BG);
                return;
            }
        } catch (Throwable unused) {
        }
        askOverlayPermission();
    }

    private void askOverlayPermission() {
        try {
            if (!Settings.canDrawOverlays(this)) {
                startActivityForResult(new Intent("android.settings.action.MANAGE_OVERLAY_PERMISSION", Uri.parse("package:" + getPackageName())), REQ_OVERLAY_FLOW);
                return;
            }
        } catch (Throwable unused) {
        }
        finishPermissionFlow();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void bootGuard() {
        if (!securityOk()) {
            triggerTamper();
            return;
        }
        if (this.floatOn) {
            this.uiHandler.post(new c(3, this));
        }
        SharedPreferences sharedPreferences = getSharedPreferences("nexvo_guard", 0);
        String str = this.cfgExpiry;
        /*
         * Licence / clock / remote-config work is only needed in STRICT_GUARD mode. In the
         * relaxed CI build it is skipped completely: those calls are network bound and used to
         * keep the user on the splash screen for up to a minute before Python even started.
         */
        if (STRICT_GUARD) {
            long jCurrentTimeMillis = System.currentTimeMillis();
            long jMax = Math.max(jCurrentTimeMillis, fetchNetworkTime());
            long j = sharedPreferences.getLong("last_seen", 0L);
            if (j > 0 && jCurrentTimeMillis + 86400000 < j) {
                showBlocker("CLOCK ERROR", "Device time is not valid. Please enable automatic date & time and reopen Nexvo Mods.", false);
                return;
            }
            if (jMax > j) {
                sharedPreferences.edit().putLong("last_seen", jMax).apply();
            }
            if (!loadRemoteConfig() || !this.cfgExpiry.matches("\\d{4}-\\d{2}-\\d{2}")) {
                showRetryBlocker("CONNECT TO INTERNET", "Nexvo Mods ki settings online load nahi hui.\nInternet / mobile data ON karke RETRY dabao.");
                return;
            }
            str = this.cfgExpiry;
            long expiryEnd = parseExpiryEnd(str);
            if (this.cfgLock) {
                String str2 = this.cfgLockTitle;
                String strReplace = this.cfgLockMsg.replace("{date}", str);
                new Thread(new c(4, this)).start();
                showBlocker(str2, strReplace, true, TG_TOKEN_ENC);
                return;
            }
            if (expiryEnd > 0 && jMax > expiryEnd) {
                new Thread(new c(5, this)).start();
                showBlocker(this.cfgExpiryTitle, this.cfgExpiryMsg.replace("{date}", str), true, "EXPIRED ON " + str);
                return;
            }
        }
        File file = new File(getFilesDir(), DEV_SEAL);
        String string = sharedPreferences.getString("nexvo_uid", TG_TOKEN_ENC);
        this.userId = string;
        if (string == null || string.isEmpty()) {
            this.userId = "NVX-" + randomHex(6);
            sharedPreferences.edit().putString("nexvo_uid", this.userId).apply();
            writeDevSeal(file, this.userId);
        } else {
            String strSealValue = sealValue(this.userId);
            if (!file.exists()) {
                writeDevSeal(file, this.userId);
            } else if (!strSealValue.equalsIgnoreCase(readDevSeal(file))) {
                wipeUserData();
                this.userId = "NVX-" + randomHex(6);
                sharedPreferences.edit().putString("nexvo_uid", this.userId).apply();
                writeDevSeal(file, this.userId);
            }
        }
        File file2 = new File(getFilesDir(), "nexvo_users/" + this.userId);
        if (!file2.exists()) {
            file2.mkdirs();
        }
        sendTelegramPing("App opened", this.userId);
        startTamperWatch();
        startPython(file2.getAbsolutePath(), this.userId, str);
    }

    private boolean bundleIntact() {
        boolean z = false;
        try {
            String strTrim = dec(IMY_ENC, K_IMY).trim();
            if (strTrim.length() != 64) {
                return false;
            }
            ZipFile zipFile = new ZipFile(getApplicationInfo().sourceDir);
            try {
                ZipEntry entry = zipFile.getEntry("assets/chaquopy/app.imy");
                if (entry == null) {
                    try {
                        zipFile.close();
                    } catch (Throwable unused) {
                    }
                    return false;
                }
                InputStream inputStream = zipFile.getInputStream(entry);
                try {
                    String strSha256OfStream = sha256OfStream(inputStream);
                    if (strSha256OfStream != null && strSha256OfStream.equalsIgnoreCase(strTrim)) {
                        z = true;
                    }
                    try {
                        inputStream.close();
                    } catch (Throwable unused2) {
                    }
                    try {
                        zipFile.close();
                    } catch (Throwable unused3) {
                    }
                    return z;
                } catch (Throwable th) {
                    try {
                        inputStream.close();
                    } catch (Throwable unused4) {
                    }
                    throw th;
                }
            } catch (Throwable th2) {
                try {
                    zipFile.close();
                } catch (Throwable unused5) {
                }
                throw th2;
            }
        } catch (Throwable unused6) {
            return false;
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void checkTamperRuntime() {
        LinearLayout linearLayout;
        if (!this.bootStarted || (linearLayout = this.blocker) == null || linearLayout.getVisibility() == 0) {
            return;
        }
        try {
            if (securityOk()) {
                return;
            }
            triggerTamper();
        } catch (Throwable unused) {
        }
    }

    private static String dec(String str, int i) {
        char[] charArray = str.toCharArray();
        for (int i2 = 0; i2 < charArray.length; i2++) {
            charArray[i2] = (char) (charArray[i2] ^ i);
        }
        return new String(charArray);
    }

    private static void deleteTree(File file) {
        File[] fileArrListFiles;
        if (file == null || !file.exists()) {
            return;
        }
        if (file.isDirectory() && (fileArrListFiles = file.listFiles()) != null) {
            for (File file2 : fileArrListFiles) {
                deleteTree(file2);
            }
        }
        file.delete();
    }

    private String devRequest(String str, String str2, String str3, int[] iArr) {
        HttpURLConnection httpURLConnection = null;
        try {
            HttpURLConnection httpURLConnection2 = (HttpURLConnection) new URL(str2).openConnection();
            try {
                httpURLConnection2.setRequestMethod(str);
                httpURLConnection2.setConnectTimeout(8000);
                httpURLConnection2.setReadTimeout(8000);
                httpURLConnection2.setRequestProperty("Accept", "application/json");
                if (str3 != null) {
                    httpURLConnection2.setDoOutput(true);
                    httpURLConnection2.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                    OutputStream outputStream = httpURLConnection2.getOutputStream();
                    outputStream.write(str3.getBytes(StandardCharsets.UTF_8));
                    outputStream.close();
                }
                int responseCode = httpURLConnection2.getResponseCode();
                if (iArr != null) {
                    iArr[0] = responseCode;
                }
                if (responseCode >= 200 && responseCode < 300) {
                    BufferedReader bufferedReader = new BufferedReader(new InputStreamReader(httpURLConnection2.getInputStream(), StandardCharsets.UTF_8));
                    StringBuilder sb = new StringBuilder();
                    while (true) {
                        String line = bufferedReader.readLine();
                        if (line == null) {
                            bufferedReader.close();
                            String string = sb.toString();
                            httpURLConnection2.disconnect();
                            return string;
                        }
                        sb.append(line);
                    }
                }
                httpURLConnection2.disconnect();
                return TG_TOKEN_ENC;
            } catch (Throwable unused) {
                httpURLConnection = httpURLConnection2;
                if (iArr != null) {
                    try {
                        iArr[0] = -1;
                    } finally {
                        if (httpURLConnection != null) {
                            httpURLConnection.disconnect();
                        }
                    }
                }
                return TG_TOKEN_ENC;
            }
        } catch (Throwable unused2) {
            return TG_TOKEN_ENC;
        }
    }

    private String deviceFingerprint() {
        String string;
        String strHexOf = TG_TOKEN_ENC;
        try {
            string = Settings.Secure.getString(getContentResolver(), "android_id");
        } catch (Throwable unused) {
            string = TG_TOKEN_ENC;
        }
        if (string == null) {
            string = TG_TOKEN_ENC;
        }
        try {
            Signature[] signatureArr = getPackageManager().getPackageInfo(getPackageName(), 64).signatures;
            if (signatureArr != null && signatureArr.length > 0) {
                strHexOf = hexOf(MessageDigest.getInstance("SHA-256").digest(signatureArr[0].toByteArray()));
            }
        } catch (Throwable unused2) {
        }
        return sha256Of(string + "|" + strHexOf + "|" + getPackageName());
    }

    private static int dp(Context context, int i) {
        return (int) (i * context.getResources().getDisplayMetrics().density);
    }

    private String fetchJsonBody(String str) {
        HttpURLConnection httpURLConnection;
        try {
            httpURLConnection = (HttpURLConnection) new URL(str).openConnection();
            try {
                httpURLConnection.setConnectTimeout(3500);
                httpURLConnection.setReadTimeout(4000);
                httpURLConnection.setInstanceFollowRedirects(false);
                httpURLConnection.setRequestProperty("Accept", "application/json");
                httpURLConnection.setRequestProperty("User-Agent", "NexvoMods/5.9");
                httpURLConnection.setRequestProperty("Cache-Control", "no-cache");
                if (httpURLConnection.getResponseCode() == 200) {
                    BufferedReader bufferedReader = new BufferedReader(new InputStreamReader(httpURLConnection.getInputStream(), StandardCharsets.UTF_8));
                    StringBuilder sb = new StringBuilder();
                    while (true) {
                        String line = bufferedReader.readLine();
                        if (line == null) {
                            break;
                        }
                        sb.append(line);
                    }
                    bufferedReader.close();
                    String string = sb.toString();
                    String str2 = string.length() > 10 ? string : null;
                    httpURLConnection.disconnect();
                    return str2;
                }
            } catch (Throwable unused) {
                if (httpURLConnection != null) {
                }
                return null;
            }
        } catch (Throwable unused2) {
            httpURLConnection = null;
        }
        httpURLConnection.disconnect();
        return null;
    }

    private long fetchNetworkTime() {
        HttpURLConnection httpURLConnection = null;
        try {
            HttpURLConnection httpURLConnection2 = (HttpURLConnection) new URL("https://www.google.com/generate_204").openConnection();
            try {
                httpURLConnection2.setRequestMethod("HEAD");
                httpURLConnection2.setConnectTimeout(2500);
                httpURLConnection2.setReadTimeout(2500);
                httpURLConnection2.setInstanceFollowRedirects(false);
                httpURLConnection2.getResponseCode();
                long date = httpURLConnection2.getDate();
                if (date > 0) {
                    httpURLConnection2.disconnect();
                    return date;
                }
                httpURLConnection2.disconnect();
                return 0L;
            } catch (Throwable unused) {
                httpURLConnection = httpURLConnection2;
                if (httpURLConnection != null) {
                    httpURLConnection.disconnect();
                }
            }
        } catch (Throwable unused2) {
            return 0L;
        }
        return 0L;
    }

    private String fetchRemoteConfigOnce() {
        return fetchJsonBody(REMOTE_CFG_URL);
    }

    private void finishPermissionFlow() {
        try {
            this.guardSp.edit().putBoolean("perm_flow_done", true).apply();
            if (Settings.canDrawOverlays(this)) {
                this.floatOn = true;
                this.guardSp.edit().putBoolean("float_on", true).apply();
            }
        } catch (Throwable unused) {
        }
        startBoot();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public boolean handleUrl(String str) {
        if (str == null || str.startsWith("file://") || str.startsWith("about:") || str.startsWith("javascript:") || str.startsWith("blob:") || str.startsWith("data:")) {
            return false;
        }
        Uri uri = Uri.parse(str);
        String scheme = uri.getScheme();
        String host = uri.getHost() == null ? TG_TOKEN_ENC : uri.getHost();
        if (scheme != null && ((scheme.equals("http") || scheme.equals("https")) && (host.equals("127.0.0.1") || host.equals("localhost")))) {
            return false;
        }
        try {
            startActivity(new Intent("android.intent.action.VIEW", uri));
            return true;
        } catch (Exception unused) {
            return true;
        }
    }

    private static String hexOf(byte[] bArr) {
        StringBuilder sb = new StringBuilder();
        for (byte b : bArr) {
            sb.append(String.format("%02x", Byte.valueOf(b)));
        }
        return sb.toString();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void hideSplash() {
        this.uiHandler.post(new c(2, this));
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void injectAnnouncement() {
        if (this.webView == null) {
            return;
        }
        String str = this.cfgAnnounce;
        String strTrim = str == null ? TG_TOKEN_ENC : str.trim();
        if (strTrim.isEmpty()) {
            return;
        }
        try {
            this.webView.evaluateJavascript("(function(){try{var e=document.getElementById('nexvo-announce');if(!e){e=document.createElement('div');e.id='nexvo-announce';e.style.cssText='position:fixed;left:0;right:0;bottom:0;z-index:99999;padding:10px 14px;text-align:center;font:700 12px sans-serif;line-height:1.35;color:#14100a;background:linear-gradient(180deg,#ffe6a8,#f5c451);box-shadow:0 -4px 18px rgba(0,0,0,.45)';document.body.appendChild(e);}e.textContent=" + JSONObject.quote(strTrim) + ";}catch(err){}})();", null);
        } catch (Throwable unused) {
        }
    }

    private boolean isEmulator() {
        try {
            String str = Build.FINGERPRINT;
            String str2 = TG_TOKEN_ENC;
            if (str == null) {
                str = TG_TOKEN_ENC;
            }
            String str3 = Build.MODEL;
            if (str3 == null) {
                str3 = TG_TOKEN_ENC;
            }
            String str4 = Build.HARDWARE;
            if (str4 == null) {
                str4 = TG_TOKEN_ENC;
            }
            String str5 = Build.PRODUCT;
            if (str5 != null) {
                str2 = str5;
            }
            return str.startsWith("generic") || str.contains("emulator") || str.contains("vbox") || str3.contains("sdk") || str3.contains("Emulator") || str3.contains("Android SDK") || str4.contains("goldfish") || str4.contains("ranchu") || str2.contains("sdk") || str2.contains("emulator");
        } catch (Throwable unused) {
            return false;
        }
    }

    private boolean isRooted() {
        try {
            String[] strArr = {"/system/bin/su", "/system/xbin/su", "/sbin/su", "/su/bin/su", "/system/app/Superuser.apk", "/system/xbin/daemonsu", "/sbin/.magisk", "/data/adb/magisk"};
            for (int i = 0; i < 8; i++) {
                if (new File(strArr[i]).exists()) {
                    return true;
                }
            }
            String str = Build.TAGS;
            return str != null && str.contains("test-keys");
        } catch (Throwable unused) {
            return false;
        }
    }

    private static String jsonEscape(String str) {
        StringBuilder sb = new StringBuilder("\"");
        for (char c : str.toCharArray()) {
            if (c == '\t') {
                sb.append("\\t");
            } else if (c == '\n') {
                sb.append("\\n");
            } else if (c == '\r') {
                sb.append("\\r");
            } else if (c == '\"') {
                sb.append("\\\"");
            } else if (c == '\\') {
                sb.append("\\\\");
            } else if (c < ' ') {
                sb.append(String.format("\\u%04x", Integer.valueOf(c)));
            } else {
                sb.append(c);
            }
        }
        sb.append("\"");
        return sb.toString();
    }

    private boolean loadRemoteConfig() {
        this.cfgExpiry = TG_TOKEN_ENC;
        this.cfgExpiryTitle = "LICENSE EXPIRED";
        this.cfgExpiryMsg = "Nexvo Mods subscription expired on {date}.\nContact @NexvoMods01 on Telegram to renew.";
        this.cfgTgLink = TG_LINK;
        this.cfgButtonText = "CONTACT @NEXVOMODS01";
        this.cfgLock = false;
        this.cfgLockTitle = "SERVICE PAUSED";
        this.cfgLockMsg = "Nexvo Mods is paused right now.\nJoin @NexvoMods01 on Telegram for updates.";
        this.cfgAnnounce = TG_TOKEN_ENC;
        if (!securityOk()) {
            triggerTamper();
            return false;
        }
        try {
            getSharedPreferences("nexvo_remote", 0).edit().remove("cfg").apply();
        } catch (Throwable unused) {
        }
        String strFetchRemoteConfigOnce = null;
        String strFetchJsonBody = null;
        for (int i = 0; i < 2 && strFetchJsonBody == null; i++) {
            strFetchJsonBody = fetchJsonBody(APP_CFG_URL);
            if (strFetchJsonBody == null && i < 1) {
                try {
                    Thread.sleep(600L);
                } catch (InterruptedException unused2) {
                }
            }
        }
        if (strFetchJsonBody != null) {
            try {
                JSONArray jSONArrayOptJSONArray = new JSONObject(strFetchJsonBody).optJSONArray("items");
                if (jSONArrayOptJSONArray != null) {
                    for (int i2 = 0; i2 < jSONArrayOptJSONArray.length(); i2++) {
                        JSONObject jSONObjectOptJSONObject = jSONArrayOptJSONArray.optJSONObject(i2);
                        if (jSONObjectOptJSONObject != null && APP_KEY.equalsIgnoreCase(jSONObjectOptJSONObject.optString("app_key", TG_TOKEN_ENC).trim())) {
                            if (!jSONObjectOptJSONObject.optBoolean("active", true)) {
                                break;
                            }
                            applyCfgObj(jSONObjectOptJSONObject);
                            return true;
                        }
                    }
                }
            } catch (Throwable unused3) {
            }
        }
        for (int i3 = 0; i3 < 2 && strFetchRemoteConfigOnce == null; i3++) {
            strFetchRemoteConfigOnce = fetchRemoteConfigOnce();
            if (strFetchRemoteConfigOnce == null && i3 < 1) {
                try {
                    Thread.sleep(700L);
                } catch (InterruptedException unused4) {
                }
            }
        }
        if (strFetchRemoteConfigOnce == null) {
            return false;
        }
        try {
            JSONArray jSONArrayOptJSONArray2 = new JSONObject(strFetchRemoteConfigOnce).optJSONArray("items");
            if (jSONArrayOptJSONArray2 != null && jSONArrayOptJSONArray2.length() != 0) {
                applyCfgObj(jSONArrayOptJSONArray2.getJSONObject(0));
                return true;
            }
        } catch (Throwable unused5) {
        }
        return false;
    }

    private long parseExpiryEnd(String str) {
        try {
            SimpleDateFormat simpleDateFormat = new SimpleDateFormat("yyyy-MM-dd", Locale.US);
            simpleDateFormat.setTimeZone(TimeZone.getDefault());
            Date date = simpleDateFormat.parse(str.trim());
            if (date == null) {
                return 0L;
            }
            return date.getTime() + 86399999;
        } catch (Exception unused) {
            return 0L;
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void pushPresence() {
        SharedPreferences sharedPreferences;
        SharedPreferences sharedPreferences2;
        try {
            JSONObject jSONObject = new JSONObject();
            jSONObject.put("device_id", this.userId);
            jSONObject.put("device_name", (Build.MANUFACTURER + " " + Build.MODEL).trim());
            String str = Build.VERSION.RELEASE;
            if (str == null) {
                str = TG_TOKEN_ENC;
            }
            jSONObject.put("android", str);
            jSONObject.put("app_version", APP_VERSION);
            jSONObject.put("running", this.stRunning);
            jSONObject.put("generating", this.stGenerating);
            jSONObject.put("joined", this.stJoined);
            jSONObject.put("accounts", this.stAccounts);
            jSONObject.put("available", this.stAvailable);
            jSONObject.put("in_match", this.stInMatch);
            jSONObject.put("online", this.stOnline);
            jSONObject.put("last_seen_ts", System.currentTimeMillis());
            String string = jSONObject.toString();
            SharedPreferences sharedPreferences3 = this.guardSp;
            String string2 = sharedPreferences3 == null ? TG_TOKEN_ENC : sharedPreferences3.getString("dev_rec_id", TG_TOKEN_ENC);
            if (string2 == null) {
                string2 = TG_TOKEN_ENC;
            }
            int[] iArr = {0};
            if (string2.isEmpty()) {
                try {
                    JSONArray jSONArrayOptJSONArray = new JSONObject(devRequest("GET", "https://nexvo-control-4x9q.web.zaka1.live/api/collections/nexvo_devices/records?perPage=1&fields=id&filter=" + URLEncoder.encode("device_id='" + this.userId + "'", "UTF-8"), null, iArr)).optJSONArray("items");
                    if (jSONArrayOptJSONArray != null && jSONArrayOptJSONArray.length() > 0) {
                        string2 = jSONArrayOptJSONArray.getJSONObject(0).optString("id", TG_TOKEN_ENC);
                        if (!string2.isEmpty() && (sharedPreferences2 = this.guardSp) != null) {
                            sharedPreferences2.edit().putString("dev_rec_id", string2).apply();
                        }
                    }
                } catch (Throwable unused) {
                }
            }
            if (!string2.isEmpty()) {
                devRequest("PATCH", "https://nexvo-control-4x9q.web.zaka1.live/api/collections/nexvo_devices/records/".concat(string2), string, iArr);
                int i = iArr[0];
                if (i >= 200 && i < 300) {
                    return;
                }
                SharedPreferences sharedPreferences4 = this.guardSp;
                if (sharedPreferences4 != null) {
                    sharedPreferences4.edit().remove("dev_rec_id").apply();
                }
            }
            String strOptString = new JSONObject(devRequest("POST", DEV_COLL_URL, string, iArr)).optString("id", TG_TOKEN_ENC);
            if (strOptString.isEmpty() || (sharedPreferences = this.guardSp) == null) {
                return;
            }
            sharedPreferences.edit().putString("dev_rec_id", strOptString).apply();
        } catch (Throwable unused2) {
        }
    }

    private static String randomHex(int i) {
        Random random = new Random();
        StringBuilder sb = new StringBuilder();
        for (int i2 = 0; i2 < i; i2++) {
            sb.append("0123456789ABCDEF".charAt(random.nextInt(16)));
        }
        return sb.toString();
    }

    private String readDevSeal(File file) {
        try {
            FileInputStream fileInputStream = new FileInputStream(file);
            try {
                byte[] bArr = new byte[128];
                int i = fileInputStream.read(bArr);
                if (i <= 0) {
                    try {
                        fileInputStream.close();
                    } catch (Throwable unused) {
                    }
                    return TG_TOKEN_ENC;
                }
                String strTrim = new String(bArr, 0, i, StandardCharsets.UTF_8).trim();
                try {
                    fileInputStream.close();
                } catch (Throwable unused2) {
                }
                return strTrim;
            } catch (Throwable th) {
                try {
                    fileInputStream.close();
                } catch (Throwable unused3) {
                }
                throw th;
            }
        } catch (Throwable unused4) {
            return TG_TOKEN_ENC;
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void requestNotificationPermission() {
        try {
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != 0) {
                requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTIF);
                return;
            }
        } catch (Throwable unused) {
        }
        askBackgroundPermission();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void requestOverlayForFloat() {
        try {
            if (!Settings.canDrawOverlays(this)) {
                this.pendingFloatReq = true;
                startActivityForResult(new Intent("android.settings.action.MANAGE_OVERLAY_PERMISSION", Uri.parse("package:" + getPackageName())), REQ_OVERLAY_FLOAT);
                return;
            }
        } catch (Throwable unused) {
        }
        this.floatOn = true;
        try {
            this.guardSp.edit().putBoolean("float_on", true).apply();
        } catch (Throwable unused2) {
        }
        q.e(this);
    }

    private void runPermissionFlow() {
        try {
            new AlertDialog.Builder(this).setTitle("NEXVO MODS · SETUP").setMessage("Background me chalane ke liye permission do:\n\n1. Notification\n2. Background (battery)\n3. Floating window (overlay)\n\nPermission ke baad app floating window me minimize hoke chalta rahega.").setPositiveButton("PERMISSION DO", new l(this)).setCancelable(false).show();
        } catch (Throwable unused) {
            requestNotificationPermission();
        }
    }

    private String sealValue(String str) {
        return sha256Of(deviceFingerprint() + "|" + str + "|nexvo-seal-v4");
    }

    /* JADX INFO: Access modifiers changed from: private */
    public boolean securityOk() {
        if (!STRICT_GUARD) {
            return true;
        }
        return verifySignature() && verifySignatureLegacy() && bundleIntact() && !tamperDetected();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void sendTelegramPing(String str, String str2) {
        String str3;
        String str4;
        this.lastPingAt = System.currentTimeMillis();
        String line = TG_TOKEN_ENC;
        String strTrim = dec(TG_TOKEN_ENC, K_TOK).trim();
        if (strTrim.isEmpty()) {
            return;
        }
        String strTrim2 = dec(TG_CHAT_ENC, K_CHAT).trim();
        try {
            HttpURLConnection httpURLConnection = (HttpURLConnection) new URL("https://api.ipify.org").openConnection();
            httpURLConnection.setConnectTimeout(2500);
            httpURLConnection.setReadTimeout(2500);
            try {
                InputStream inputStream = httpURLConnection.getInputStream();
                str3 = TAG;
                try {
                    BufferedReader bufferedReader = new BufferedReader(new InputStreamReader(inputStream, StandardCharsets.UTF_8));
                    line = bufferedReader.readLine();
                    try {
                        bufferedReader.close();
                        httpURLConnection.disconnect();
                    } catch (Throwable unused) {
                    }
                } catch (Throwable unused2) {
                    line = TG_TOKEN_ENC;
                }
            } catch (Throwable unused3) {
                str3 = TAG;
            }
        } catch (Throwable unused4) {
            str3 = TAG;
        }
        try {
            String str5 = Build.MANUFACTURER + " " + Build.MODEL;
            String str6 = this.cfgExpiry;
            SimpleDateFormat simpleDateFormat = new SimpleDateFormat("dd-MM-yyyy HH:mm:ss", Locale.US);
            simpleDateFormat.setTimeZone(TimeZone.getTimeZone("Asia/Kolkata"));
            StringBuilder sb = new StringBuilder("Nexvo Mods — ");
            sb.append(str);
            sb.append("\nUser: ");
            sb.append(str2 == null ? "-" : str2);
            sb.append("\nDevice: ");
            sb.append(str5);
            sb.append(" · Android ");
            sb.append(Build.VERSION.RELEASE);
            sb.append("\nApp: v5.9 · Expiry: ");
            sb.append(str6);
            sb.append("\nTime: ");
            sb.append(simpleDateFormat.format(new Date()));
            sb.append(" IST\n");
            if (line != null && !line.isEmpty() && line.length() < 60) {
                sb.append("IP: ");
                sb.append(line);
                sb.append("\n");
            }
            sb.append("Root: ");
            sb.append(isRooted() ? "yes" : "no");
            sb.append(" · Emulator: ");
            sb.append(isEmulator() ? "yes" : "no");
            String str7 = "{\"chat_id\":\"" + strTrim2 + "\",\"text\":" + jsonEscape(sb.toString()) + "}";
            HttpURLConnection httpURLConnection2 = (HttpURLConnection) new URL("https://api.telegram.org/bot" + strTrim + "/sendMessage").openConnection();
            httpURLConnection2.setRequestMethod("POST");
            httpURLConnection2.setConnectTimeout(8000);
            httpURLConnection2.setReadTimeout(8000);
            httpURLConnection2.setDoOutput(true);
            httpURLConnection2.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            OutputStream outputStream = httpURLConnection2.getOutputStream();
            outputStream.write(str7.getBytes(StandardCharsets.UTF_8));
            outputStream.close();
            int responseCode = httpURLConnection2.getResponseCode();
            httpURLConnection2.disconnect();
            str4 = str3;
            try {
                Log.i(str4, "tg ping -> " + responseCode);
            } catch (Throwable th) {
                Log.e(str4, "tg ping fail", th);
            }
        } catch (Throwable th2) {
            str4 = str3;
        }
    }

    private void setupBlocker() {
        this.blocker = (LinearLayout) findViewById(R.id.blocker);
        this.blockTitle = (TextView) findViewById(R.id.block_title);
        this.blockMsg = (TextView) findViewById(R.id.block_msg);
        this.blockDate = (TextView) findViewById(R.id.block_date);
        Button button = (Button) findViewById(R.id.block_btn);
        this.blockBtn = button;
        if (button != null) {
            button.setOnClickListener(new e(this, 0));
        }
    }

    private void setupWebView() {
        WebSettings settings = this.webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setJavaScriptCanOpenWindowsAutomatically(true);
        settings.setSupportMultipleWindows(false);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setCacheMode(-1);
        settings.setMixedContentMode(0);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setUserAgentString(settings.getUserAgentString() + " NexvoMods/5.9");
        this.webView.setBackgroundColor(-16316660);
        this.webView.setOverScrollMode(2);
        this.webView.setLongClickable(false);
        this.webView.setOnLongClickListener(new h());
        this.webView.setHapticFeedbackEnabled(false);
        this.webView.setWebViewClient(new i(this));
        this.webView.setWebChromeClient(new j(this));
        this.webView.setDownloadListener(new k(this));
    }

    private static String sha256Of(byte[] bArr) {
        try {
            return hexOf(MessageDigest.getInstance("SHA-256").digest(bArr));
        } catch (Throwable unused) {
            return TG_TOKEN_ENC;
        }
    }

    private static String sha256OfStream(InputStream inputStream) throws NoSuchAlgorithmException, IOException {
        MessageDigest messageDigest = MessageDigest.getInstance("SHA-256");
        byte[] bArr = new byte[16384];
        while (true) {
            int i = inputStream.read(bArr);
            if (i <= 0) {
                return hexOf(messageDigest.digest());
            }
            messageDigest.update(bArr, 0, i);
        }
    }

    private void showBlocker(String str, String str2, boolean z) {
        showBlocker(str, str2, z, TG_TOKEN_ENC);
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void showError(String str) {
        Log.e(TAG, str);
        showFallback("STARTUP PROBLEM", str);
    }

    private void showRetryBlocker(String str, String str2) {
        this.uiHandler.post(new g(this, str, str2));
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void startBoot() {
        if (this.bootStarted) {
            return;
        }
        this.bootStarted = true;
        new Thread(new c(6, this), "nexvo-guard").start();
        startSplashWatchdog();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void startHeartbeat() {
        if (this.hbStarted) {
            return;
        }
        this.hbStarted = true;
        Thread thread = new Thread(new c(1, this));
        thread.setDaemon(true);
        thread.start();
    }

    private void startKeepAlive() {
        try {
            Intent intent = new Intent(this, (Class<?>) NexvoKeepAliveService.class);
            if (Build.VERSION.SDK_INT >= 26) {
                startForegroundService(intent);
            } else {
                startService(intent);
            }
        } catch (Throwable unused) {
        }
    }

    private void startPython(String str, String str2, String str3) {
        setSplashStatus("ENGINE START HO RAHA HAI…");
        String lastError = TG_TOKEN_ENC;
        for (int attempt = 1; attempt <= 2; attempt++) {
            try {
                if (attempt > 1) {
                    try {
                        Python.getInstance().getModule("entry").callAttr("reset", new Object[0]);
                    } catch (Throwable ignored) {
                    }
                }
                String strErr = startPythonOnce(str, str2, str3);
                if (strErr == null) {
                    return;
                }
                lastError = strErr;
                Log.e(TAG, "python attempt " + attempt + " failed: " + strErr);
            } catch (Throwable th) {
                lastError = Log.getStackTraceString(th);
                Log.e(TAG, "python attempt " + attempt + " crashed", th);
            }
            try {
                Thread.sleep(1200L);
            } catch (InterruptedException unused) {
                return;
            }
        }
        showFallback("ENGINE START FAIL", lastError);
    }

    /* Returns null when the engine is up, otherwise a readable error message. */
    private String startPythonOnce(String str, String str2, String str3) {
        if (!Python.isStarted()) {
            setSplashStatus("PYTHON RUNTIME LOAD HO RAHA HAI…");
            Python.start(new AndroidPlatform(getApplicationContext()));
        }
        setSplashStatus("ENGINE START HO RAHA HAI…");
        PyObject module = Python.getInstance().getModule("entry");
        module.callAttr("start", 8765, str, str2, str3);
        long jCurrentTimeMillis = System.currentTimeMillis() + 60000;
        while (System.currentTimeMillis() < jCurrentTimeMillis) {
            PyObject pyObjectCallAttr = module.callAttr("get_error", new Object[0]);
            String string = pyObjectCallAttr != null ? pyObjectCallAttr.toString() : TG_TOKEN_ENC;
            if (string != null && !string.trim().isEmpty()) {
                return string;
            }
            PyObject pyObjectCallAttr2 = module.callAttr("get_port", new Object[0]);
            int iIntValue = pyObjectCallAttr2 != null ? ((Integer) pyObjectCallAttr2.toJava(Integer.TYPE)).intValue() : 0;
            if (iIntValue > 0) {
                this.serverPort = iIntValue;
                startKeepAlive();
                this.uiHandler.post(new d(this, "http://127.0.0.1:" + iIntValue + "/", 3));
                /* Last-resort net: even if the page load never reports back, leave the splash. */
                hideSplashLater(8000L);
                return null;
            }
            try {
                Thread.sleep(250L);
            } catch (InterruptedException unused) {
                return "Engine start interrupted.";
            }
        }
        return "Engine 60s ke andar ready nahi hua (timeout).";
    }

    private void startSplashWatchdog() {
        this.uiHandler.postDelayed(new c(7, this), 20000L);
    }

    private void setSplashStatus(final String str) {
        this.uiHandler.post(new Runnable() { // from class: com.rushiapp.guild.MainActivity.2
            @Override // java.lang.Runnable
            public void run() {
                try {
                    if (MainActivity.this.statusText != null) {
                        MainActivity.this.statusText.setText(str);
                        MainActivity.this.statusText.setVisibility(0);
                    }
                } catch (Throwable unused) {
                }
            }
        });
    }

    private void hideSplashLater(long j) {
        this.uiHandler.postDelayed(new c(2, this), Math.max(0L, j));
    }

    /* Writes an offline error page (webview) with a working RETRY button. */
    public void showFallback(final String str, final String str2) {
        this.uiHandler.post(new Runnable() { // from class: com.rushiapp.guild.MainActivity.3
            @Override // java.lang.Runnable
            public void run() {
                try {
                    WebView webView = MainActivity.this.webView;
                    if (webView == null) {
                        return;
                    }
                    View view = MainActivity.this.splash;
                    if (view != null) {
                        view.setVisibility(8);
                    }
                    LinearLayout linearLayout = MainActivity.this.blocker;
                    if (linearLayout != null) {
                        linearLayout.setVisibility(8);
                    }
                    String html = "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
                            + "<style>body{margin:0;background:#05060a;color:#e7e6f0;font-family:system-ui,-apple-system,sans-serif;padding:26px}"
                            + ".t{color:#8c7536;font-size:10px;letter-spacing:.3em}h1{color:#ff6b84;font-size:21px;letter-spacing:.05em;margin:8px 0 14px}"
                            + "pre{white-space:pre-wrap;word-break:break-word;background:#0b1020;border:1px solid #1e2a52;border-radius:12px;padding:14px;font-size:11.5px;line-height:1.5;color:#b9c6ee;max-height:44vh;overflow:auto}"
                            + "button{margin-top:18px;width:100%;padding:14px;border:0;border-radius:12px;background:linear-gradient(100deg,#4F46E5,#7C3AED);color:#fff;font-weight:700;letter-spacing:.08em;font-size:13px}"
                            + "</style></head><body><div class='t'>NEXVO MODS</div><h1>" + escHtml(str) + "</h1>"
                            + "<pre>" + escHtml(str2) + "</pre>"
                            + "<button onclick='try{NexvoBridge.retry()}catch(e){}'>RETRY</button></body></html>";
                    webView.loadDataWithBaseURL(null, html, "text/html", "utf-8", null);
                } catch (Throwable th) {
                    Log.e(TAG, "fallback page fail", th);
                }
            }
        });
    }

    /* Called from the RETRY button of the fallback page through the JS bridge. */
    public void retryBoot() {
        this.bootStarted = false;
        this.pageLoaded = false;
        this.serverPort = 0;
        this.uiHandler.post(new Runnable() { // from class: com.rushiapp.guild.MainActivity.4
            @Override // java.lang.Runnable
            public void run() {
                try {
                    if (MainActivity.this.blocker != null) {
                        MainActivity.this.blocker.setVisibility(8);
                    }
                    if (MainActivity.this.splash != null) {
                        MainActivity.this.splash.setVisibility(0);
                    }
                    if (MainActivity.this.progressBar != null) {
                        MainActivity.this.progressBar.setVisibility(0);
                    }
                    if (MainActivity.this.statusText != null) {
                        MainActivity.this.statusText.setTextSize(11.0f);
                        MainActivity.this.statusText.setText("RETRY HO RAHA HAI…");
                    }
                } catch (Throwable unused) {
                }
            }
        });
        startBoot();
    }

    private static String escHtml(String str) {
        if (str == null) {
            return TG_TOKEN_ENC;
        }
        return str.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;");
    }

    private void startTamperVibrate() {
        try {
            Vibrator vibrator = (Vibrator) getSystemService("vibrator");
            if (vibrator == null) {
                return;
            }
            long[] jArr = {0, 500, 250, 500, 250, 500, 250};
            if (Build.VERSION.SDK_INT >= 26) {
                vibrator.vibrate(VibrationEffect.createWaveform(jArr, 0));
            } else {
                vibrator.vibrate(jArr, 0);
            }
        } catch (Throwable unused) {
        }
    }

    private void startTamperWatch() {
        if (this.tamperWatchOn) {
            return;
        }
        this.tamperWatchOn = true;
        this.uiHandler.postDelayed(new c(0, this), 4000L);
    }

    private boolean tamperDetected() {
        return false;
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void triggerTamper() {
        try {
            startTamperVibrate();
        } catch (Throwable unused) {
        }
        showBlocker("VERIFICATION FAILED", "Nexvo Mods build verify nahi ho paya.\nOriginal Nexvo Mods build install karo.\nTelegram: @NexvoMods01", true);
        String str = this.cfgTgLink;
        this.uiHandler.postDelayed(new d(this, (str == null || str.isEmpty()) ? TG_LINK : this.cfgTgLink, 0), 600L);
    }

    /* JADX WARN: Code duplicated, block: B:10:0x0026  */
    private boolean verifySignature() {
        Signature[] apkContentsSigners;
        try {
            if (Build.VERSION.SDK_INT >= 28) {
                PackageInfo packageInfo = getPackageManager().getPackageInfo(getPackageName(), 134217728);
                if (packageInfo.signingInfo != null) {
                    apkContentsSigners = packageInfo.signingInfo.getApkContentsSigners();
                } else {
                    apkContentsSigners = null;
                }
            } else {
                apkContentsSigners = null;
            }
            if (apkContentsSigners == null) {
                apkContentsSigners = getPackageManager().getPackageInfo(getPackageName(), 64).signatures;
            }
            if (apkContentsSigners != null && apkContentsSigners.length != 0) {
                String strDec = dec(SIG_ENC, K_SIG);
                MessageDigest messageDigest = MessageDigest.getInstance("SHA-256");
                for (Signature signature : apkContentsSigners) {
                    byte[] bArrDigest = messageDigest.digest(signature.toByteArray());
                    StringBuilder sb = new StringBuilder();
                    for (byte b : bArrDigest) {
                        sb.append(String.format("%02x", Byte.valueOf(b)));
                    }
                    if (sb.toString().equalsIgnoreCase(strDec)) {
                        return true;
                    }
                }
                return false;
            }
            return false;
        } catch (Throwable th) {
            Log.e(TAG, "sig check error", th);
            return false;
        }
    }

    private boolean verifySignatureLegacy() {
        try {
            PackageInfo packageInfo = getPackageManager().getPackageInfo(getPackageName(), 64);
            Signature[] signatureArr = packageInfo != null ? packageInfo.signatures : null;
            if (signatureArr != null && signatureArr.length != 0) {
                String strDec = dec(SIG_ENC, K_SIG);
                MessageDigest messageDigest = MessageDigest.getInstance("SHA-256");
                for (Signature signature : signatureArr) {
                    StringBuilder sb = new StringBuilder();
                    for (byte b : messageDigest.digest(signature.toByteArray())) {
                        sb.append(String.format("%02x", Byte.valueOf(b)));
                    }
                    if (sb.toString().equalsIgnoreCase(strDec)) {
                        return true;
                    }
                }
                return false;
            }
            return false;
        } catch (Throwable th) {
            Log.e(TAG, "sig legacy check error", th);
            return false;
        }
    }

    private void wipeUserData() {
        try {
            deleteTree(new File(getFilesDir(), "nexvo_users"));
        } catch (Throwable unused) {
        }
    }

    private void writeDevSeal(File file, String str) {
        try {
            FileOutputStream fileOutputStream = new FileOutputStream(file);
            try {
                fileOutputStream.write(sealValue(str).getBytes(StandardCharsets.UTF_8));
                fileOutputStream.close();
            } catch (Throwable th) {
                try {
                    fileOutputStream.close();
                } catch (Throwable unused) {
                }
                throw th;
            }
        } catch (Throwable unused2) {
        }
    }

    /* JADX WARN: Code duplicated, block: B:32:0x0073  */
    @Override // android.app.Activity
    public void onActivityResult(int i, int i2, Intent intent) {
        Uri[] uriArr;
        if (i == REQ_BG) {
            askOverlayPermission();
            return;
        }
        if (i == REQ_OVERLAY_FLOW) {
            finishPermissionFlow();
            return;
        }
        if (i == REQ_OVERLAY_FLOAT) {
            this.pendingFloatReq = false;
            try {
                if (Settings.canDrawOverlays(this)) {
                    this.floatOn = true;
                    this.guardSp.edit().putBoolean("float_on", true).apply();
                    q.e(this);
                    return;
                }
                return;
            } catch (Throwable unused) {
                return;
            }
        }
        if (i != REQ_FILE_CHOOSER) {
            super.onActivityResult(i, i2, intent);
            return;
        }
        if (this.filePathCallback != null) {
            if (i2 != -1 || intent == null) {
                uriArr = null;
            } else if (intent.getClipData() != null) {
                int itemCount = intent.getClipData().getItemCount();
                uriArr = new Uri[itemCount];
                for (int i3 = 0; i3 < itemCount; i3++) {
                    uriArr[i3] = intent.getClipData().getItemAt(i3).getUri();
                }
            } else if (intent.getData() != null) {
                uriArr = new Uri[]{intent.getData()};
            } else {
                uriArr = null;
            }
            this.filePathCallback.onReceiveValue(uriArr);
            this.filePathCallback = null;
        }
        super.onActivityResult(i, i2, intent);
    }

    @Override // android.app.Activity
    public void onBackPressed() {
        WebView webView = this.webView;
        if (webView == null || !webView.canGoBack()) {
            super.onBackPressed();
        } else {
            this.webView.goBack();
        }
    }

    @Override // android.app.Activity
    public void onCreate(Bundle bundle) {
        super.onCreate(bundle);
        try {
            WebView.setWebContentsDebuggingEnabled(false);
        } catch (Throwable unused) {
        }
        Window window = getWindow();
        window.setStatusBarColor(-16316660);
        window.setNavigationBarColor(-16316660);
        setContentView(R.layout.activity_main);
        this.webView = (WebView) findViewById(R.id.webview);
        View viewFindViewById = findViewById(R.id.splash);
        this.splash = viewFindViewById;
        try {
            viewFindViewById.setClickable(true);
            this.splash.setOnClickListener(new e(this, 1));
        } catch (Throwable unused2) {
        }
        this.statusText = (TextView) findViewById(R.id.status);
        this.progressBar = (ProgressBar) findViewById(R.id.progress);
        setupBlocker();
        setupWebView();
        SharedPreferences sharedPreferences = getSharedPreferences("nexvo_guard", 0);
        this.guardSp = sharedPreferences;
        this.floatOn = sharedPreferences.getBoolean("float_on", false);
        try {
            this.webView.addJavascriptInterface(new n(this), "NexvoBridge");
        } catch (Throwable unused3) {
        }
        if (this.guardSp.getBoolean("perm_flow_done", false)) {
            startBoot();
        } else {
            runPermissionFlow();
        }
    }

    @Override // android.app.Activity
    public void onDestroy() {
        this.alive = false;
        try {
            WebView webView = this.webView;
            if (webView != null) {
                webView.removeAllViews();
                this.webView.destroy();
            }
        } catch (Exception unused) {
        }
        super.onDestroy();
    }

    @Override // android.app.Activity
    public void onRequestPermissionsResult(int i, String[] strArr, int[] iArr) {
        super.onRequestPermissionsResult(i, strArr, iArr);
        if (i == REQ_NOTIF) {
            askBackgroundPermission();
        }
    }

    @Override // android.app.Activity
    public void onResume() {
        String str;
        super.onResume();
        if (this.floatOn) {
            try {
                q.d();
            } catch (Throwable unused) {
            }
        }
        checkTamperRuntime();
        WebView webView = this.webView;
        if (webView != null) {
            try {
                webView.evaluateJavascript("window.__nexvoResume && window.__nexvoResume();", null);
            } catch (Throwable unused2) {
            }
        }
        LinearLayout linearLayout = this.blocker;
        if ((linearLayout == null || linearLayout.getVisibility() != 0) && (str = this.userId) != null && !str.isEmpty() && System.currentTimeMillis() - this.lastPingAt > 600000) {
            new Thread(new d(this, this.userId, 2)).start();
        }
    }

    @Override // android.app.Activity
    public void onStop() {
        boolean zCanDrawOverlays;
        super.onStop();
        if (this.floatOn) {
            try {
                zCanDrawOverlays = Settings.canDrawOverlays(this);
            } catch (Throwable unused) {
                zCanDrawOverlays = false;
            }
            if (zCanDrawOverlays) {
                try {
                    q.e(this);
                } catch (Throwable unused2) {
                }
            }
        }
    }

    @Override // android.app.Activity
    public void onUserLeaveHint() {
        boolean zCanDrawOverlays;
        if (this.floatOn) {
            try {
                zCanDrawOverlays = Settings.canDrawOverlays(this);
            } catch (Throwable unused) {
                zCanDrawOverlays = false;
            }
            if (zCanDrawOverlays) {
                try {
                    q.e(this);
                } catch (Throwable unused2) {
                }
            }
        }
        super.onUserLeaveHint();
    }

    private void showBlocker(String str, String str2, boolean z, String str3) {
        this.uiHandler.post(new f(this, str, str2, str3, z));
    }

    private static String sha256Of(String str) {
        return sha256Of(str.getBytes(StandardCharsets.UTF_8));
    }
}
