plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

android {
    namespace = "com.rushiapp.guild"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.rushiapp.guild"
        minSdk = 24
        targetSdk = 34
        versionCode = 45
        versionName = "1.0"
    }
    /* Stable signing key: har build same key se sign hota hai, isliye naya
       APK purane ke upar DIRECT install hota hai (uninstall ki zaroorat nahi).
       Key repo ke andar hai — ye personal app hai, Play Store par nahi jaata. */
    signingConfigs {
        create("stable") {
            storeFile = file("../keystore/rushi.p12")
            storeType = "PKCS12"
            storePassword = "rushi1234"
            keyAlias = "rushi"
            keyPassword = "rushi1234"
        }
    }
    buildTypes {
        getByName("debug") {
            signingConfig = signingConfigs.getByName("stable")
        }
        getByName("release") {
            signingConfig = signingConfigs.getByName("stable")
            isMinifyEnabled = false
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }
    packaging {
        jniLibs {
            useLegacyPackaging = true
        }
    }
}

chaquopy {
    defaultConfig {
        version = (findProperty("chaquopy.version") as String?) ?: "3.10"
        android.defaultConfig.ndk {
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
        pip {
            install("requests")
            install("urllib3")
            install("pycryptodome")
            install("PySocks")
        }
    }
}
