package a;

import android.content.Intent;
import android.net.Uri;
import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class d implements Runnable {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ int f1a;
    public final /* synthetic */ String b;
    public final /* synthetic */ MainActivity c;

    public /* synthetic */ d(MainActivity mainActivity, String str, int i) {
        this.f1a = i;
        this.c = mainActivity;
        this.b = str;
    }

    @Override // java.lang.Runnable
    public final void run() {
        switch (this.f1a) {
            case 0:
                try {
                    this.c.startActivity(new Intent("android.intent.action.VIEW", Uri.parse(this.b)));
                } catch (Throwable unused) {
                    return;
                }
                break;
            case 1:
                MainActivity mainActivity = this.c;
                if (mainActivity.splash != null) {
                    mainActivity.splash.setVisibility(0);
                }
                if (mainActivity.progressBar != null) {
                    mainActivity.progressBar.setVisibility(8);
                }
                if (mainActivity.statusText != null) {
                    mainActivity.statusText.setVisibility(0);
                    mainActivity.statusText.setText(this.b);
                    mainActivity.statusText.setTextSize(12.0f);
                }
                break;
            case 2:
                this.c.sendTelegramPing("App opened", this.b);
                break;
            default:
                MainActivity mainActivity2 = this.c;
                if (mainActivity2.statusText != null) {
                    mainActivity2.statusText.setText("SECURE CONSOLE KHUL RAHA HAI…");
                }
                mainActivity2.webView.loadUrl(this.b);
                break;
        }
    }
}
