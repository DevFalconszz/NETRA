package dev.netra.mobile

import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import javax.net.ssl.SSLException

class CorePinTest {
    private fun serverWith(certificate: HeldCertificate): MockWebServer {
        val certs = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        return MockWebServer().apply { useHttps(certs.sslSocketFactory(), false); start() }
    }

    private fun selfSigned() = HeldCertificate.Builder().addSubjectAlternativeName("localhost").build()
    private val login = """{"access_token":"acesso_ok","refresh_token":"refresh_ok"}"""

    @Test fun pinnedClientAcceptsOnlyTheConfirmedKey() {
        val certificate = selfSigned()
        val server = serverWith(certificate)
        try {
            server.enqueue(MockResponse().setBody(login))
            val url = server.url("/api/v1").toString()
            val tokens = CoreClient(url, SpkiPin.of(certificate.certificate)).login("u", "s")
            assertEquals("acesso_ok", tokens.accessToken)
            // Outra chave (mesmo nome, até com CA válida) deve ser recusada.
            val other = SpkiPin.of(selfSigned().certificate)
            assertThrows(SSLException::class.java) { CoreClient(url, other).login("u", "s") }
        } finally { server.shutdown() }
    }

    @Test fun pinnedClientIgnoresHostnameButNotKey() {
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName("outro.nome.local").build()
        val server = serverWith(certificate)
        try {
            server.enqueue(MockResponse().setBody(login))
            // O certificado não cobre "localhost", mas a chave confirmada é a do servidor.
            assertEquals("acesso_ok", CoreClient(server.url("/api/v1").toString(), SpkiPin.of(certificate.certificate)).login("u", "s").accessToken)
        } finally { server.shutdown() }
    }

    @Test fun unpinnedClientStillRejectsSelfSignedCertificate() {
        val server = serverWith(selfSigned())
        try {
            assertThrows(SSLException::class.java) { CoreClient(server.url("/api/v1").toString()).login("u", "s") }
        } finally { server.shutdown() }
    }

    @Test fun probeReadsFingerprintWithoutSendingAnyRequest() {
        val certificate = selfSigned()
        val server = serverWith(certificate)
        try {
            val read = FingerprintProbe.fetch(server.url("/api/v1").toString())
            assertEquals(SpkiPin.of(certificate.certificate), read)
            assertEquals(0, server.requestCount)
        } finally { server.shutdown() }
    }

    @Test fun probeRejectsInsecureUrlBeforeConnecting() {
        assertThrows(IllegalArgumentException::class.java) { FingerprintProbe.fetch("http://localhost/api/v1") }
    }

    @Test fun pinParsingAndDisplayRoundTrip() {
        val pin = SpkiPin.of(selfSigned().certificate)
        val shown = pin.display()
        assertEquals(32, shown.split(":").size)
        assertEquals(pin, SpkiPin.parse(shown))
        assertEquals(pin, SpkiPin.parse(shown.replace(":", " ").lowercase()))
        assertNotEquals(pin, SpkiPin.of(selfSigned().certificate))
        assertTrue(!pin.toString().contains(shown))
        for (bad in listOf("", "ABC", "ZZ".repeat(32), shown + "00")) {
            assertThrows(IllegalArgumentException::class.java) { SpkiPin.parse(bad) }
        }
    }
}
