plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

android {
    namespace = "com.nexvo.craftland"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.nexvo.craftland"
        minSdk = 24
        targetSdk = 34
        versionCode = 30
        versionName = "5.9"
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
