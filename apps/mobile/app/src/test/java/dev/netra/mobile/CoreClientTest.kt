package dev.netra.mobile

import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import org.json.JSONObject
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.SSLHandshakeException

class CoreClientTest {
    @Test fun httpsLoginReadAndLogoutUseExpectedHeaders() {
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName("localhost").build()
        val serverCertificates = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        val clientCertificates = HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build()
        val previous = HttpsURLConnection.getDefaultSSLSocketFactory()
        val server = MockWebServer()
        server.useHttps(serverCertificates.sslSocketFactory(), false)
        server.start()
        try {
            HttpsURLConnection.setDefaultSSLSocketFactory(clientCertificates.sslSocketFactory())
            server.enqueue(MockResponse().setBody("""{"access_token":"token_sintetico","refresh_token":"nao_usado"}"""))
            server.enqueue(MockResponse().setBody("""{"data":[],"pagination":{"total":0}}"""))
            server.enqueue(MockResponse().setBody("""{"data":[],"pagination":{"total":0}}"""))
            server.enqueue(MockResponse().setBody("""{"data":[],"pagination":{"total":0}}"""))
            server.enqueue(MockResponse().setBody("""{"access_token":"novo_access","refresh_token":"novo_refresh"}"""))
            server.enqueue(MockResponse().setResponseCode(204))
            val client = CoreClient(server.url("/api/v1").toString())
            val initial = client.login("operador.sintetico", "senha-sintetica")
            val token = initial.accessToken
            assertEquals(0, client.assets(token).getJSONArray("data").length())
            client.assets(token, 50, "AP & salão")
            client.incidents(token, 50)
            assertThrows(IllegalArgumentException::class.java) { client.assets(token, -1) }
            assertThrows(IllegalArgumentException::class.java) { client.assets(token, query = "x".repeat(121)) }
            val rotated = client.refresh(initial.refreshToken)
            client.logout(rotated.accessToken)
            val login = server.takeRequest()
            assertEquals("/api/v1/auth/login", login.path)
            assertEquals("operador.sintetico", JSONObject(login.body.readUtf8()).getString("username"))
            val read = server.takeRequest()
            assertEquals("Bearer token_sintetico", read.getHeader("Authorization"))
            assertEquals("/api/v1/assets?limit=50", read.path)
            assertEquals("/api/v1/assets?limit=50&offset=50&q=AP+%26+sal%C3%A3o", server.takeRequest().path)
            assertEquals("/api/v1/incidents?limit=50&offset=50", server.takeRequest().path)
            val refresh = server.takeRequest()
            assertEquals("/api/v1/auth/refresh", refresh.path)
            assertEquals("nao_usado", JSONObject(refresh.body.readUtf8()).getString("refresh_token"))
            val logout = server.takeRequest()
            assertEquals("/api/v1/auth/logout", logout.path)
            assertEquals("Bearer novo_access", logout.getHeader("Authorization"))
        } finally {
            HttpsURLConnection.setDefaultSSLSocketFactory(previous)
            server.shutdown()
        }
    }

    @Test fun rejectsUntrustedCertificate() {
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName("localhost").build()
        val server = MockWebServer()
        server.useHttps(HandshakeCertificates.Builder().heldCertificate(certificate).build().sslSocketFactory(), false)
        server.start()
        try {
            val client = CoreClient(server.url("/api/v1").toString())
            assertThrows(SSLHandshakeException::class.java) { client.login("sintetico", "senha-sintetica") }
        } finally {
            server.shutdown()
        }
    }

    @Test fun refusesRedirectInsteadOfForwardingCredentials() {
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName("localhost").build()
        val previous = HttpsURLConnection.getDefaultSSLSocketFactory()
        val server = MockWebServer()
        server.useHttps(HandshakeCertificates.Builder().heldCertificate(certificate).build().sslSocketFactory(), false)
        server.start()
        try {
            HttpsURLConnection.setDefaultSSLSocketFactory(
                HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build().sslSocketFactory()
            )
            server.enqueue(MockResponse().setResponseCode(302).setHeader("Location", "http://example.com/"))
            val client = CoreClient(server.url("/api/v1").toString())
            val failure = assertThrows(CoreClient.Failure::class.java) { client.login("sintetico", "senha-sintetica") }
            assertEquals(302, failure.status)
            assertEquals(1, server.requestCount)
        } finally {
            HttpsURLConnection.setDefaultSSLSocketFactory(previous)
            server.shutdown()
        }
    }
}
