import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
}

val keystoreProps = Properties().apply {
    val propsFile = rootProject.file("keystore.properties")
    if (propsFile.isFile) {
        propsFile.inputStream().use { load(it) }
    }
}

val signingStorePath = System.getenv("SIGNING_KEYSTORE_PATH")
    ?: keystoreProps.getProperty("storeFile")
val signingStorePassword = System.getenv("SIGNING_KEYSTORE_PASSWORD")
    ?: keystoreProps.getProperty("storePassword")
val signingKeyAlias = System.getenv("SIGNING_KEY_ALIAS")
    ?: keystoreProps.getProperty("keyAlias")
val signingKeyPassword = System.getenv("SIGNING_KEY_PASSWORD")
    ?: keystoreProps.getProperty("keyPassword")

val signingKeystoreFile = signingStorePath
    ?.takeIf { it.isNotBlank() }
    ?.let { path ->
        val f = file(path)
        if (f.isAbsolute) f else rootProject.file(path)
    }

val hasReleaseSigning = signingKeystoreFile != null &&
    signingKeystoreFile.isFile &&
    !signingStorePassword.isNullOrBlank() &&
    !signingKeyAlias.isNullOrBlank() &&
    !signingKeyPassword.isNullOrBlank()

android {
    namespace = "com.chrisworkgit.watchface.roulette"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.chrisworkgit.watchface.roulette"
        // Requires Wear OS 5+ (API 34) and Watch Face Format v2
        minSdk = 34
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
    }

    signingConfigs {
        if (hasReleaseSigning) {
            create("release") {
                storeFile = signingKeystoreFile
                storePassword = signingStorePassword
                keyAlias = signingKeyAlias
                keyPassword = signingKeyPassword
            }
        }
    }

    buildTypes {
        debug {
            isShrinkResources = false
        }
        release {
            isMinifyEnabled = true
            // Keep false so WFF drawable/raw resources referenced by watchface.xml are never stripped
            isShrinkResources = false
            signingConfig = if (hasReleaseSigning) {
                signingConfigs.getByName("release")
            } else {
                logger.lifecycle("INFO: No release keystore configured — signing release build with debug key.")
                signingConfigs.getByName("debug")
            }
        }
    }

    lint {
        checkReleaseBuilds = false
    }
}
