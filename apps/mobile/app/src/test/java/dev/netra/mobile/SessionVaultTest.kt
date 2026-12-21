package dev.netra.mobile

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.security.GeneralSecurityException
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey

private class MemoryStorage : BlobStorage {
    var blob: ByteArray? = null
    var failRead = false
    override fun read(): ByteArray? { if (failRead) error("leitura"); return blob }
    override fun write(blob: ByteArray) { this.blob = blob }
    override fun delete() { blob = null }
}

class SessionVaultTest {
    private fun key(): SecretKey = KeyGenerator.getInstance("AES").apply { init(256) }.generateKey()
    private val url = "https://core.exemplo.local:8443/api/v1"
    private val tokens = SessionTokens("acesso_sintetico_abc", "refresh_sintetico_xyz")

    @Test fun sealedBlobRoundTripsAndNeverContainsPlaintext() {
        val k = key()
        val vault = AesGcmVault({ k })
        val blob = vault.seal("segredo-sintetico".toByteArray())
        assertFalse(String(blob, Charsets.ISO_8859_1).contains("segredo"))
        assertArrayEquals("segredo-sintetico".toByteArray(), vault.open(blob))
        // IV aleatório: o mesmo texto nunca produz o mesmo blob.
        assertFalse(blob.contentEquals(vault.seal("segredo-sintetico".toByteArray())))
    }

    @Test fun tamperedTruncatedOrWrongKeyIsRejected() {
        val k = key()
        val vault = AesGcmVault({ k })
        val blob = vault.seal("x".repeat(40).toByteArray())
        val flipped = blob.copyOf().also { it[it.size - 1] = (it[it.size - 1].toInt() xor 1).toByte() }
        assertThrows(GeneralSecurityException::class.java) { vault.open(flipped) }
        assertThrows(GeneralSecurityException::class.java) { vault.open(blob.copyOf(10)) }
        assertThrows(GeneralSecurityException::class.java) { vault.open(blob.copyOf().also { it[0] = 9 }) }
        val other = key()
        assertThrows(GeneralSecurityException::class.java) { AesGcmVault({ other }).open(blob) }
    }

    @Test fun storeSavesLoadsAndClears() {
        val k = key(); val storage = MemoryStorage()
        val store = VaultSessionStore(AesGcmVault({ k }), storage)
        assertNull(store.load())
        store.save(url, tokens)
        assertFalse(String(storage.blob!!, Charsets.ISO_8859_1).contains("refresh_sintetico"))
        val loaded = store.load()!!
        assertEquals(url, loaded.url)
        assertEquals("acesso_sintetico_abc", loaded.tokens.accessToken)
        assertEquals("refresh_sintetico_xyz", loaded.tokens.refreshToken)
        store.clear()
        assertNull(storage.blob)
    }

    @Test fun corruptedOrKeyInvalidatedBlobIsDiscarded() {
        val storage = MemoryStorage()
        VaultSessionStore(AesGcmVault({ key() }), storage).save(url, tokens)
        val rotatedKey = key()
        assertNull(VaultSessionStore(AesGcmVault({ rotatedKey }), storage).load())
        assertNull(storage.blob)
    }

    @Test fun readFailureYieldsNoSession() {
        val storage = MemoryStorage().apply { failRead = true }
        assertNull(VaultSessionStore(AesGcmVault({ key() }), storage).load())
    }

    @Test fun codecRejectsInsecureOrInvalidContent() {
        assertThrows(IllegalArgumentException::class.java) { SessionCodec.encode("http://core.local/api/v1", tokens) }
        assertThrows(IllegalArgumentException::class.java) { SessionCodec.encode(url, SessionTokens("com espaço", "ok_token")) }
        fun raw(json: String) = json.toByteArray()
        assertThrows(Exception::class.java) { SessionCodec.decode(raw("""{"v":3,"url":"$url","access":"a","refresh":"b"}""")) }
        assertThrows(Exception::class.java) { SessionCodec.decode(raw("""{"v":1,"url":"http://x/api/v1","access":"a","refresh":"b"}""")) }
        assertThrows(Exception::class.java) { SessionCodec.decode(raw("""{"v":1,"url":"$url","access":"igual","refresh":"igual"}""")) }
        assertTrue(SessionCodec.decode(SessionCodec.encode(url, tokens)).url == url)
    }

    @Test fun pinIsStoredEncryptedAndRestored() {
        val k = key(); val storage = MemoryStorage()
        val store = VaultSessionStore(AesGcmVault({ k }), storage)
        val pin = SpkiPin.parse("AB".repeat(32))
        store.save(url, tokens, pin)
        assertFalse(String(storage.blob!!, Charsets.ISO_8859_1).contains("AB:AB"))
        assertEquals(pin, store.load()!!.pin)
        store.save(url, tokens)
        assertNull(store.load()!!.pin)
    }

    @Test fun codecAcceptsLegacyV1AndRejectsBadPin() {
        val legacy = """{"v":1,"url":"$url","access":"acesso_a","refresh":"refresh_b"}""".toByteArray()
        assertNull(SessionCodec.decode(legacy).pin)
        val bad = """{"v":2,"url":"$url","access":"acesso_a","refresh":"refresh_b","pin":"nao-e-hex"}""".toByteArray()
        assertThrows(Exception::class.java) { SessionCodec.decode(bad) }
    }
}
