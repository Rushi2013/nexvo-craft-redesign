package a;

import android.widget.TextView;

/* JADX INFO: loaded from: classes.dex */
public final class o implements Runnable {
    @Override // java.lang.Runnable
    public final void run() {
        try {
            TextView textView = q.c;
            if (textView != null) {
                textView.setText(String.valueOf(q.g));
            }
            TextView textView2 = q.d;
            if (textView2 != null) {
                textView2.setText(String.valueOf(q.h));
            }
            TextView textView3 = q.e;
            if (textView3 != null) {
                textView3.setText(String.valueOf(q.i));
            }
            TextView textView4 = q.f;
            if (textView4 != null) {
                textView4.setText(q.j ? "● LIVE" : "● IDLE");
                q.f.setTextColor(q.j ? -7085190 : -7431747);
            }
        } catch (Throwable unused) {
        }
    }
}
