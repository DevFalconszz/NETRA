plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "dev.netra.mobile"
    compileSdk = 36

    defaultConfig {
        applicationId = "dev.netra.mobile"
        minSdk = 26
        targetSdk = 36
        versionCode = 10
        versionName = "0.1.9-experimental"
    }
    // Assinatura de release: só se as quatro variáveis existirem (nunca versionar chave ou senha).
    // Sem elas, o release continua sem assinatura, como antes. Veja docs/operations/ASSINATURA-ANDROID.md.
    val releaseKeystore = System.getenv("NETRA_KEYSTORE_FILE")
    val releaseKeystorePassword = System.getenv("NETRA_KEYSTORE_PASSWORD")
    val releaseKeyAlias = System.getenv("NETRA_KEY_ALIAS")
    val releaseKeyPassword = System.getenv("NETRA_KEY_PASSWORD")
    val canSignRelease = listOf(releaseKeystore, releaseKeystorePassword, releaseKeyAlias, releaseKeyPassword)
        .all { !it.isNullOrEmpty() }
    signingConfigs {
        if (canSignRelease) create("release") {
            storeFile = file(releaseKeystore!!)
            storePassword = releaseKeystorePassword
            keyAlias = releaseKeyAlias
            keyPassword = releaseKeyPassword
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            if (canSignRelease) signingConfig = signingConfigs.getByName("release")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
    testImplementation("com.squareup.okhttp3:mockwebserver:4.12.0")
    testImplementation("com.squareup.okhttp3:okhttp-tls:4.12.0")
}
