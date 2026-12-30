package a;

import android.app.DownloadManager;
import android.net.Uri;
import android.os.Environment;
import android.webkit.DownloadListener;
import android.webkit.URLUtil;
import android.widget.Toast;
import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class k implements DownloadListener {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ MainActivity f7a;

    public k(MainActivity mainActivity) {
        this.f7a = mainActivity;
    }

    @Override // android.webkit.DownloadListener
    public final void onDownloadStart(String str, String str2, String str3, String str4, long j) {
        MainActivity mainActivity = this.f7a;
        try {
            DownloadManager.Request request = new DownloadManager.Request(Uri.parse(str));
            String strGuessFileName = URLUtil.guessFileName(str, str3, str4);
            request.setNotificationVisibility(1);
            request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, strGuessFileName);
            ((DownloadManager) mainActivity.getSystemService("download")).enqueue(request);
            Toast.makeText(mainActivity, "Download shuru: " + strGuessFileName, 0).show();
        } catch (Exception e) {
            Toast.makeText(mainActivity, "Download fail: " + e.getMessage(), 1).show();
        }
    }
}
