package a;

import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.widget.LinearLayout;
import com.rushiapp.guild.MainActivity;
import org.json.JSONObject;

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
}
