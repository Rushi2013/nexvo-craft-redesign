package com.chaquo.python;

import org.jetbrains.annotations.NotNull;

/* JADX INFO: loaded from: classes.dex */
public class Kwarg {

    @NotNull
    public String key;
    public Object value;

    public Kwarg(@NotNull String str, Object obj) {
        this.key = str;
        this.value = obj;
    }
}
