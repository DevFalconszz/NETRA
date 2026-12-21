package dev.netra.mobile

import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.assertThrows
import org.junit.Test
import java.net.URLDecoder
import java.time.Instant
import javax.net.ssl.HttpsURLConnection

class MetricSeriesRequestTest {
    private val id = "11111111-1111-4111-8111-111111111111"

    @Test fun requestsBoundedWindowAndParsesSeries() {
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName("localhost").build()
        val serverCertificates = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        val clientCertificates = HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build()
        val previous = HttpsURLConnection.getDefaultSSLSocketFactory()
        val server = MockWebServer()
        server.useHttps(serverCertificates.sslSocketFactory(), false)
        server.start()
        try {
            HttpsURLConnection.setDefaultSSLSocketFactory(clientCertificates.sslSocketFactory())
            server.enqueue(MockResponse().setBody("""{"unit":"percent","samples":[{"captured_at":"2026-01-01T00:00:00Z","value":42.5}]}"""))
            val client = CoreClient(server.url("/api/v1").toString())
            val series = client.metricSeries("token_sintetico", id, "cpu", 24)
            assertEquals(listOf(42.5), series.values)
            val request = server.takeRequest()
            assertEquals("Bearer token_sintetico", request.getHeader("Authorization"))
            assertTrue(request.path!!.startsWith("/api/v1/assets/$id/metrics?metric=cpu&from="))
            val query = URLDecoder.decode(request.requestUrl!!.query, "UTF-8").split("&").associate { it.substringBefore("=") to it.substringAfter("=") }
            val hours = (Instant.parse(query.getValue("to")).epochSecond - Instant.parse(query.getValue("from")).epochSecond) / 3600
            assertEquals(24L, hours)
            assertEquals("240", query["limit"])
            assertThrows(IllegalArgumentException::class.java) { client.metricSeries("t", id, "cpu", 169) }
            assertThrows(IllegalArgumentException::class.java) { client.metricSeries("t", id, "../x", 24) }
            assertThrows(IllegalArgumentException::class.java) { client.metricSeries("t", "nao-uuid", "cpu", 24) }
        } finally {
            HttpsURLConnection.setDefaultSSLSocketFactory(previous)
            server.shutdown()
        }
    }
}
