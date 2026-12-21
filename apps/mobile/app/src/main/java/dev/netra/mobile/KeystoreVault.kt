package dev.netra.mobile

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.KeyStore
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey

/** Chave AES-256 não exportável no Android Keystore. Só executa em aparelho; não validada ainda. */
object KeystoreVault {
    private const val ALIAS = "netra.session.key.v1"
    private const val PROVIDER = "AndroidKeyStore"

    private fun key(): SecretKey {
        val store = KeyStore.getInstance(PROVIDER).apply { load(null) }
        (store.getKey(ALIAS, null) as? SecretKey)?.let { return it }
        val spec = KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setRandomizedEncryptionRequired(false)
            .build()
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, PROVIDER).apply { init(spec) }.generateKey()
    }

    fun vault(): Vault = AesGcmVault(::key)

    /** Apaga a chave: qualquer blob salvo deixa de ser legível. */
    fun destroy() {
        runCatching { KeyStore.getInstance(PROVIDER).apply { load(null) }.deleteEntry(ALIAS) }
    }

    fun store(context: Context): VaultSessionStore = VaultSessionStore(vault(), PrefsBlobStorage(context))

    /** Perfil do Core (endereço e identidade confirmada): mesma chave, contexto de cifra distinto. */
    fun profileStore(context: Context): VaultProfileStore =
        VaultProfileStore(AesGcmVault(::key, aad = "netra.profile.v1".toByteArray()), PrefsBlobStorage(context, "netra_profile"))
}

/** Armazena o blob cifrado em SharedPreferences privadas, sem backup (allowBackup=false). */
class PrefsBlobStorage(context: Context, name: String = "netra_session") : BlobStorage {
    private val prefs = context.applicationContext.getSharedPreferences(name, Context.MODE_PRIVATE)
    override fun read(): ByteArray? = prefs.getString("blob", null)?.let { android.util.Base64.decode(it, android.util.Base64.NO_WRAP) }
    override fun write(blob: ByteArray) { check(prefs.edit().putString("blob", android.util.Base64.encodeToString(blob, android.util.Base64.NO_WRAP)).commit()) }
    override fun delete() { prefs.edit().clear().commit() }
}
