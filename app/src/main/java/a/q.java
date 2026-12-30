package a;

import android.content.Context;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.provider.Settings;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.TextView;

/* JADX INFO: loaded from: classes.dex */
public abstract class q {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public static LinearLayout f12a = null;
    public static WindowManager b = null;
    public static TextView c = null;
    public static TextView d = null;
    public static TextView e = null;
    public static TextView f = null;
    public static volatile int g = 0;
    public static volatile int h = 0;
    public static volatile int i = 0;
    public static volatile boolean j = false;

    public static TextView a(Context context, String str, int i2) {
        TextView textView = new TextView(context);
        textView.setText(str);
        textView.setTextColor(i2);
        textView.setTextSize(7.0f);
        textView.setLetterSpacing(0.12f);
        textView.setTypeface(Typeface.MONOSPACE, 1);
        textView.setGravity(1);
        return textView;
    }

    public static TextView b(Context context, String str) {
        TextView textView = new TextView(context);
        textView.setText(str);
        textView.setTextColor(-1);
        textView.setTextSize(17.0f);
        textView.setTypeface(Typeface.create("sans-serif", 1));
        textView.setGravity(1);
        return textView;
    }

    public static int c(Context context, float f2) {
        return (int) (f2 * context.getResources().getDisplayMetrics().density);
    }

    public static synchronized void d() {
        LinearLayout linearLayout;
        try {
            WindowManager windowManager = b;
            if (windowManager != null && (linearLayout = f12a) != null) {
                windowManager.removeView(linearLayout);
            }
        } catch (Throwable unused) {
        }
        f12a = null;
        c = null;
        d = null;
        e = null;
        f = null;
    }

    public static synchronized void e(Context context) {
        boolean zCanDrawOverlays;
        if (f12a != null) {
            return;
        }
        if (context != null) {
            try {
                zCanDrawOverlays = Settings.canDrawOverlays(context);
            } catch (Throwable unused) {
                zCanDrawOverlays = false;
            }
            if (zCanDrawOverlays) {
                try {
                    Context applicationContext = context.getApplicationContext();
                    WindowManager windowManager = (WindowManager) applicationContext.getSystemService("window");
                    b = windowManager;
                    if (windowManager == null) {
                        return;
                    }
                    LinearLayout linearLayout = new LinearLayout(applicationContext);
                    linearLayout.setOrientation(1);
                    linearLayout.setPadding(c(applicationContext, 14.0f), c(applicationContext, 9.0f), c(applicationContext, 14.0f), c(applicationContext, 11.0f));
                    LinearLayout linearLayout2 = new LinearLayout(applicationContext);
                    linearLayout2.setOrientation(0);
                    linearLayout2.setGravity(16);
                    TextView textView = new TextView(applicationContext);
                    textView.setText("NEXVO MODS");
                    textView.setTextColor(-670639);
                    textView.setTextSize(10.0f);
                    textView.setTypeface(Typeface.DEFAULT_BOLD);
                    textView.setLetterSpacing(0.16f);
                    linearLayout2.addView(textView, new LinearLayout.LayoutParams(0, -2, 1.0f));
                    TextView textView2 = new TextView(applicationContext);
                    f = textView2;
                    textView2.setText(j ? "● LIVE" : "● IDLE");
                    f.setTextColor(j ? -7085190 : -7431747);
                    f.setTextSize(8.0f);
                    f.setLetterSpacing(0.12f);
                    f.setGravity(8388613);
                    linearLayout2.addView(f);
                    linearLayout.addView(linearLayout2);
                    LinearLayout linearLayout3 = new LinearLayout(applicationContext);
                    linearLayout3.setOrientation(0);
                    linearLayout3.setGravity(17);
                    linearLayout3.setPadding(0, c(applicationContext, 5.0f), 0, 0);
                    c = b(applicationContext, String.valueOf(g));
                    d = b(applicationContext, String.valueOf(h));
                    e = b(applicationContext, String.valueOf(i));
                    LinearLayout linearLayout4 = new LinearLayout(applicationContext);
                    linearLayout4.setOrientation(1);
                    linearLayout4.setGravity(17);
                    linearLayout4.addView(c);
                    linearLayout4.addView(a(applicationContext, "IN MATCH", -8519728));
                    LinearLayout linearLayout5 = new LinearLayout(applicationContext);
                    linearLayout5.setOrientation(1);
                    linearLayout5.setGravity(17);
                    linearLayout5.addView(d);
                    linearLayout5.addView(a(applicationContext, "ONLINE", -7431747));
                    LinearLayout linearLayout6 = new LinearLayout(applicationContext);
                    linearLayout6.setOrientation(1);
                    linearLayout6.setGravity(17);
                    linearLayout6.addView(e);
                    linearLayout6.addView(a(applicationContext, "IDs", -7431747));
                    LinearLayout.LayoutParams layoutParams = new LinearLayout.LayoutParams(0, -2, 1.0f);
                    layoutParams.setMargins(c(applicationContext, 6.0f), 0, c(applicationContext, 6.0f), 0);
                    linearLayout3.addView(linearLayout4, layoutParams);
                    linearLayout3.addView(linearLayout5, new LinearLayout.LayoutParams(0, -2, 1.0f));
                    linearLayout3.addView(linearLayout6, layoutParams);
                    linearLayout.addView(linearLayout3);
                    GradientDrawable gradientDrawable = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{-233959142, -234486005});
                    gradientDrawable.setCornerRadius(c(applicationContext, 18.0f));
                    gradientDrawable.setStroke(c(applicationContext, 1.0f), -638204847);
                    linearLayout.setBackground(gradientDrawable);
                    linearLayout.setElevation(c(applicationContext, 10.0f));
                    WindowManager.LayoutParams layoutParams2 = new WindowManager.LayoutParams(-2, -2, Build.VERSION.SDK_INT >= 26 ? 2038 : 2002, 8, -3);
                    layoutParams2.gravity = 8388659;
                    layoutParams2.x = c(applicationContext, 16.0f);
                    layoutParams2.y = c(applicationContext, 180.0f);
                    linearLayout.setOnTouchListener(new p(layoutParams2, applicationContext));
                    b.addView(linearLayout, layoutParams2);
                    f12a = linearLayout;
                } catch (Throwable unused2) {
                    f12a = null;
                }
            }
        }
    }
}
