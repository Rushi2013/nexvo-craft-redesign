package a;

import android.content.Context;
import android.content.Intent;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import com.nexvo.craftland.MainActivity;

/* JADX INFO: loaded from: classes.dex */
public final class p implements View.OnTouchListener {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public int f11a;
    public int b;
    public float c;
    public float d;
    public boolean e;
    public final /* synthetic */ WindowManager.LayoutParams f;
    public final /* synthetic */ Context g;

    public p(WindowManager.LayoutParams layoutParams, Context context) {
        this.f = layoutParams;
        this.g = context;
    }

    @Override // android.view.View.OnTouchListener
    public final boolean onTouch(View view, MotionEvent motionEvent) {
        Context context = this.g;
        int action = motionEvent.getAction();
        WindowManager.LayoutParams layoutParams = this.f;
        if (action == 0) {
            this.f11a = layoutParams.x;
            this.b = layoutParams.y;
            this.c = motionEvent.getRawX();
            this.d = motionEvent.getRawY();
            this.e = false;
            return true;
        }
        if (action == 1) {
            try {
                if (this.e) {
                    q.b.updateViewLayout(view, layoutParams);
                } else {
                    Intent intent = new Intent(context, (Class<?>) MainActivity.class);
                    intent.addFlags(805306368);
                    context.startActivity(intent);
                }
            } catch (Throwable unused) {
            }
            return true;
        }
        if (action != 2) {
            return false;
        }
        int rawX = (int) (motionEvent.getRawX() - this.c);
        int rawY = (int) (motionEvent.getRawY() - this.d);
        if (Math.abs(rawX) > 6 || Math.abs(rawY) > 6) {
            this.e = true;
        }
        if (this.e) {
            layoutParams.x = this.f11a + rawX;
            layoutParams.y = this.b + rawY;
            try {
                q.b.updateViewLayout(view, layoutParams);
            } catch (Throwable unused2) {
            }
        }
        return true;
    }
}
