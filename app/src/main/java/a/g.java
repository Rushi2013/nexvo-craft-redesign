package a;

import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class g implements Runnable {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ String f4a;
    public final /* synthetic */ String b;
    public final /* synthetic */ MainActivity c;

    public g(MainActivity mainActivity, String str, String str2) {
        this.c = mainActivity;
        this.f4a = str;
        this.b = str2;
    }

    @Override // java.lang.Runnable
    public final void run() {
        MainActivity mainActivity = this.c;
        mainActivity.blockRetry = true;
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
                mainActivity.blockTitle.setText(this.f4a);
            }
            if (mainActivity.blockMsg != null) {
                mainActivity.blockMsg.setText(this.b);
            }
            if (mainActivity.blockDate != null) {
                mainActivity.blockDate.setVisibility(8);
            }
            if (mainActivity.blockBtn != null) {
                mainActivity.blockBtn.setText("RETRY");
                mainActivity.blockBtn.setVisibility(0);
            }
        }
    }
}
