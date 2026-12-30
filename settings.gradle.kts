pluginManagement {
    repositories {
        maven { url = uri("https://plugins.gradle.org/m2") }
        google()
        mavenCentral()
    }
}
plugins {
    id("com.android.application") version "9.5.3" apply false
    id("com.chaquo.python") version "17.2.0" apply false
    id("org.jetbrains.kotlin.android") version "2.2.20" apply false
}
include(":app")
