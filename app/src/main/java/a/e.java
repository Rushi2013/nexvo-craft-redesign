package a;

import android.content.Intent;
import android.net.Uri;
import android.view.View;
import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class e implements View.OnClickListener {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ int f2a;
    public final /* synthetic */ MainActivity b;

    public /* synthetic */ e(MainActivity mainActivity, int i) {
        this.f2a = i;
        this.b = mainActivity;
    }

    @Override // android.view.View.OnClickListener
    public final void onClick(View view) {
        switch (this.f2a) {
            case 0:
                MainActivity mainActivity = this.b;
                if (mainActivity.blockRetry) {
                    mainActivity.blockRetry = false;
                    if (mainActivity.blocker != null) {
                        mainActivity.blocker.setVisibility(8);
                    }
                    if (mainActivity.splash != null) {
                        mainActivity.splash.setVisibility(0);
                    }
                    mainActivity.bootStarted = false;
                    mainActivity.startBoot();
                } else {
                    try {
                        mainActivity.startActivity(new Intent("android.intent.action.VIEW", Uri.parse(mainActivity.cfgTgLink)));
                    } catch (Throwable unused) {
                        return;
                    }
                }
                break;
            default:
                MainActivity mainActivity2 = this.b;
                if (mainActivity2.splash != null && mainActivity2.splash.getVisibility() == 0 && !mainActivity2.pageLoaded) {
                    mainActivity2.bootStarted = false;
                    if (mainActivity2.statusText != null) {
                        mainActivity2.statusText.setTextSize(13.0f);
                        mainActivity2.statusText.setText("SECURE CONSOLE LOAD HO RAHA HAI…");
                    }
                    mainActivity2.startBoot();
                    break;
                }
                break;
        }
    }
}
