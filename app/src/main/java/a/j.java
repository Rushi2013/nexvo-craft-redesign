package a;

import android.content.Intent;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.widget.Toast;
import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class j extends WebChromeClient {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ MainActivity f6a;

    public j(MainActivity mainActivity) {
        this.f6a = mainActivity;
    }

    @Override // android.webkit.WebChromeClient
    public final void onProgressChanged(WebView webView, int i) {
        MainActivity mainActivity = this.f6a;
        if (mainActivity.progressBar != null) {
            mainActivity.progressBar.setVisibility(i >= 100 ? 8 : 0);
            mainActivity.progressBar.setProgress(i);
        }
        if (i >= 100) {
            mainActivity.hideSplash();
        }
    }

    /* JADX WARN: Code duplicated, block: B:10:0x0026 A[DONT_INVERT] */
    /* JADX WARN: Code duplicated, block: B:11:0x0028 A[Catch: Exception -> 0x0040, TryCatch #0 {Exception -> 0x0040, blocks: (B:7:0x0016, B:9:0x001c, B:13:0x0034, B:11:0x0028, B:12:0x002d), top: B:17:0x0016 }] */
    /* JADX WARN: Code duplicated, block: B:12:0x002d A[Catch: Exception -> 0x0040, TryCatch #0 {Exception -> 0x0040, blocks: (B:7:0x0016, B:9:0x001c, B:13:0x0034, B:11:0x0028, B:12:0x002d), top: B:17:0x0016 }] */
    @Override // android.webkit.WebChromeClient
    public final boolean onShowFileChooser(WebView webView, ValueCallback valueCallback, WebChromeClient.FileChooserParams fileChooserParams) {
        Intent intentCreateIntent;
        MainActivity mainActivity = this.f6a;
        if (mainActivity.filePathCallback != null) {
            mainActivity.filePathCallback.onReceiveValue(null);
        }
        mainActivity.filePathCallback = valueCallback;
        if (fileChooserParams != null) {
            try {
                if (fileChooserParams.getMode() == 1) {
                    intentCreateIntent = fileChooserParams.createIntent();
                    intentCreateIntent.putExtra("android.intent.extra.ALLOW_MULTIPLE", true);
                } else if (fileChooserParams != null) {
                    intentCreateIntent = fileChooserParams.createIntent();
                } else {
                    intentCreateIntent = new Intent("android.intent.action.GET_CONTENT");
                }
            } catch (Exception unused) {
                mainActivity.filePathCallback = null;
                Toast.makeText(mainActivity, "File picker open nahi hua", 0).show();
                return false;
            }
        } else if (fileChooserParams != null) {
            intentCreateIntent = fileChooserParams.createIntent();
        } else {
            intentCreateIntent = new Intent("android.intent.action.GET_CONTENT");
        }
        mainActivity.startActivityForResult(Intent.createChooser(intentCreateIntent, "File select karo"), 1001);
        return true;
    }
}
