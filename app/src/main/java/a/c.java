package a;

import android.provider.Settings;
import android.util.Log;
import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class c implements Runnable {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ int f0a;
    public final /* synthetic */ Object b;

    public /* synthetic */ c(int i, Object obj) {
        this.f0a = i;
        this.b = obj;
    }

    @Override // java.lang.Runnable
    public final void run() {
        boolean zCanDrawOverlays;
        switch (this.f0a) {
            case 0:
                MainActivity mainActivity = (MainActivity) this.b;
                if (mainActivity.isFinishing()) {
                    return;
                }
                mainActivity.checkTamperRuntime();
                if (mainActivity.tamperWatchOn) {
                    mainActivity.uiHandler.postDelayed(this, 4000L);
                    return;
                }
                return;
            case 1:
                break;
            case 2:
                MainActivity mainActivity2 = (MainActivity) this.b;
                if (mainActivity2.splash != null) {
                    mainActivity2.splash.setVisibility(8);
                    return;
                }
                return;
            case 3:
                MainActivity mainActivity3 = (MainActivity) this.b;
                try {
                    zCanDrawOverlays = Settings.canDrawOverlays(mainActivity3);
                    break;
                } catch (Throwable unused) {
                    zCanDrawOverlays = false;
                }
                if (zCanDrawOverlays) {
                    q.e(mainActivity3);
                    return;
                }
                return;
            case 4:
                MainActivity mainActivity4 = (MainActivity) this.b;
                mainActivity4.sendTelegramPing("App opened — LOCKED by owner", mainActivity4.userId);
                return;
            case 5:
                MainActivity mainActivity5 = (MainActivity) this.b;
                mainActivity5.sendTelegramPing("App opened — EXPIRED LICENSE", mainActivity5.userId);
                return;
            case 6:
                MainActivity mainActivity6 = (MainActivity) this.b;
                try {
                    mainActivity6.bootGuard();
                    return;
                } catch (Throwable th) {
                    Log.e("NexvoMods", "bootGuard fail", th);
                    mainActivity6.showError("Boot error: " + th);
                    return;
                }
            case 7:
                MainActivity mainActivity7 = (MainActivity) this.b;
                try {
                    if (mainActivity7.pageLoaded) {
                        mainActivity7.hideSplash();
                    } else if (mainActivity7.splash != null && mainActivity7.splash.getVisibility() == 0 && mainActivity7.statusText != null) {
                        mainActivity7.statusText.setVisibility(0);
                        mainActivity7.statusText.setTextSize(12.0f);
                        mainActivity7.statusText.setText("Loading slow… tap karo RETRY ke liye");
                    }
                    return;
                } catch (Throwable unused2) {
                    return;
                }
            default:
                ((n) this.b).f10a.requestOverlayForFloat();
                return;
        }
        while (true) {
            MainActivity mainActivity8 = (MainActivity) this.b;
            if (!mainActivity8.alive) {
                return;
            }
            try {
                if (mainActivity8.hasStateReport && mainActivity8.userId != null && !mainActivity8.userId.isEmpty()) {
                    mainActivity8.pushPresence();
                }
            } catch (Throwable unused3) {
            }
            try {
                Thread.sleep(30000L);
            } catch (InterruptedException unused4) {
                return;
            }
        }
    }
}
