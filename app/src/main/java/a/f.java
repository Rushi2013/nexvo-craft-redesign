package a;

import android.widget.TextView;
import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class f implements Runnable {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ String f3a;
    public final /* synthetic */ String b;
    public final /* synthetic */ String c;
    public final /* synthetic */ boolean d;
    public final /* synthetic */ MainActivity e;

    public f(MainActivity mainActivity, String str, String str2, String str3, boolean z) {
        this.e = mainActivity;
        this.f3a = str;
        this.b = str2;
        this.c = str3;
        this.d = z;
    }

    @Override // java.lang.Runnable
    public final void run() {
        MainActivity mainActivity = this.e;
        mainActivity.blockRetry = false;
        if (mainActivity.splash != null) {
            mainActivity.splash.setVisibility(8);
        }
        if (mainActivity.webView != null) {
            try {
                mainActivity.webView.loadUrl("about:blank");
            } catch (Throwable unused) {
            }
        }
        if (mainActivity.blocker != null) {
            mainActivity.blocker.setVisibility(0);
            if (mainActivity.blockTitle != null) {
                mainActivity.blockTitle.setText(this.f3a);
            }
            if (mainActivity.blockMsg != null) {
                mainActivity.blockMsg.setText(this.b);
            }
            if (mainActivity.blockDate != null) {
                TextView textView = mainActivity.blockDate;
                String str = this.c;
                textView.setText(str == null ? "" : str);
                mainActivity.blockDate.setVisibility((str == null || str.isEmpty()) ? 8 : 0);
            }
            if (mainActivity.blockBtn != null) {
                mainActivity.blockBtn.setText(mainActivity.cfgButtonText);
                mainActivity.blockBtn.setVisibility(this.d ? 0 : 8);
            }
        }
    }
}
