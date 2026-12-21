package dev.netra.mobile

import java.security.GeneralSecurityException
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Cifra e autentica um blob. A chave nunca é exposta; no Android ela vive no Keystore. */
interface Vault {
    fun seal(plain: ByteArray): ByteArray
    /** Lança [GeneralSecurityException] se o blob foi adulterado ou a chave mudou. */
    fun open(blob: ByteArray): ByteArray
}

/** AES-256-GCM com IV aleatório de 12 bytes: formato `versão(1) || iv(12) || cifrado+tag`. */
class AesGcmVault(
    private val key: () -> SecretKey,
    private val random: SecureRandom = SecureRandom(),
    private val aad: ByteArray = "netra.session.v1".toByteArray(),
) : Vault {
    override fun seal(plain: ByteArray): ByteArray {
        val iv = ByteArray(IV_BYTES).also(random::nextBytes)
        val cipher = Cipher.getInstance(TRANSFORMATION).apply { init(Cipher.ENCRYPT_MODE, key(), GCMParameterSpec(TAG_BITS, iv)) }
        cipher.updateAAD(aad)
        return byteArrayOf(VERSION) + iv + cipher.doFinal(plain)
    }

    override fun open(blob: ByteArray): ByteArray {
        if (blob.size < 1 + IV_BYTES + TAG_BITS / 8 || blob[0] != VERSION) throw GeneralSecurityException("Formato inválido.")
        val iv = blob.copyOfRange(1, 1 + IV_BYTES)
        val cipher = Cipher.getInstance(TRANSFORMATION).apply { init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(TAG_BITS, iv)) }
        cipher.updateAAD(aad)
        return cipher.doFinal(blob, 1 + IV_BYTES, blob.size - 1 - IV_BYTES)
    }

    private companion object {
        const val VERSION: Byte = 1
        const val IV_BYTES = 12
        const val TAG_BITS = 128
        const val TRANSFORMATION = "AES/GCM/NoPadding"
    }
}

/** Onde o blob cifrado fica; separado para permitir teste sem Android. */
interface BlobStorage {
    fun read(): ByteArray?
    fun write(blob: ByteArray)
    fun delete()
}

class StoredSession(val url: String, val tokens: SessionTokens, val pin: SpkiPin? = null)

/** Persistência da sessão: nada em claro; qualquer falha de leitura descarta o que estava salvo. */
class VaultSessionStore(private val vault: Vault, private val storage: BlobStorage) {
    fun save(url: String, tokens: SessionTokens, pin: SpkiPin? = null) {
        val plain = SessionCodec.encode(url, tokens, pin)
        try { storage.write(vault.seal(plain)) } finally { plain.fill(0) }
    }

    fun load(): StoredSession? {
        val blob = try { storage.read() } catch (_: Exception) { null } ?: return null
        return try {
            val plain = vault.open(blob)
            try { SessionCodec.decode(plain) } finally { plain.fill(0) }
        } catch (_: Exception) {
            // Adulteração, chave invalidada ou formato antigo: não tentar recuperar.
            clear()
            null
        }
    }

    fun clear() { try { storage.delete() } catch (_: Exception) { /* já não há o que apagar */ } }
}
