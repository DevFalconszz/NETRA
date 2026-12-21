package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Test
import java.security.GeneralSecurityException
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey

class CoreProfileTest {
    private class Memory : BlobStorage {
        var blob: ByteArray? = null
        override fun read() = blob
        override fun write(blob: ByteArray) { this.blob = blob }
        override fun delete() { blob = null }
    }

    private val url = "https://192.0.2.10:8443/api/v1"
    private val pinText = (1..32).joinToString(":") { "%02X".format(it) }
    private fun key(): SecretKey = KeyGenerator.getInstance("AES").apply { init(256) }.generateKey()
    private fun vault(k: SecretKey, aad: String = "netra.profile.v1") = AesGcmVault({ k }, aad = aad.toByteArray())

    @Test fun roundTripWithAndWithoutPinAndNothingInClear() {
        val k = key(); val storage = Memory(); val store = VaultProfileStore(vault(k), storage)
        store.save(CoreProfile(url, SpkiPin.parse(pinText)))
        assertFalse(String(storage.blob!!, Charsets.ISO_8859_1).contains("192.0.2"))
        val loaded = store.load()!!
        assertEquals(url, loaded.url); assertEquals(SpkiPin.parse(pinText), loaded.pin)
        store.save(CoreProfile(url, null))
        assertNull(store.load()!!.pin)
    }

    @Test fun tamperedOrForeignBlobIsDiscarded() {
        val k = key(); val storage = Memory(); val store = VaultProfileStore(vault(k), storage)
        store.save(CoreProfile(url, null))
        storage.blob = storage.blob!!.also { it[it.size - 1] = (it[it.size - 1].toInt() xor 1).toByte() }
        assertNull(store.load()); assertNull(storage.blob)
    }

    @Test fun sessionBlobCannotBeReadAsProfileBecauseOfDistinctContext() {
        val k = key()
        val sessionBlob = vault(k, "netra.session.v1").seal(ProfileCodec.encode(CoreProfile(url, null)))
        assertThrows(GeneralSecurityException::class.java) { vault(k).open(sessionBlob) }
        val storage = Memory().also { it.blob = sessionBlob }
        assertNull(VaultProfileStore(vault(k), storage).load())
    }

    @Test fun insecureUrlIsNeverStoredOrAccepted() {
        assertThrows(Exception::class.java) { ProfileCodec.encode(CoreProfile("http://192.0.2.10/api/v1", null)) }
        val bad = """{"v":1,"url":"http://192.0.2.10/api/v1"}""".toByteArray()
        assertThrows(Exception::class.java) { ProfileCodec.decode(bad) }
        assertNotNull(ProfileCodec.decode(ProfileCodec.encode(CoreProfile(url, null))))
    }
}
