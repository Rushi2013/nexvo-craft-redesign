package a;

/* JADX INFO: loaded from: classes.dex */
public final class m implements Runnable {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    public final /* synthetic */ boolean f9a;
    public final /* synthetic */ n b;

    public m(n nVar, boolean z) {
        this.b = nVar;
        this.f9a = z;
    }

    @Override // java.lang.Runnable
    public final void run() {
        boolean z = this.f9a;
        n nVar = this.b;
        if (z) {
            nVar.f10a.requestOverlayForFloat();
            return;
        }
        nVar.f10a.floatOn = false;
        try {
            nVar.f10a.guardSp.edit().putBoolean("float_on", false).apply();
        } catch (Throwable unused) {
        }
        q.d();
    }
}
