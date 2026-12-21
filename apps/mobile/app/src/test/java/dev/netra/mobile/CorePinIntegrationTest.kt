package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assume.assumeTrue
import org.junit.Test
import javax.net.ssl.SSLException

/**
 * Opt-in: o Core de teste usa o certificado gerado por `python -m app.tls_setup`. A impressão digital
 * calculada pelo Python precisa coincidir com a lida pelo Kotlin, e o login fixado funciona sem CA.
 */
class CorePinIntegrationTest {
    @Test fun fingerprintFromCoreToolMatchesProbeAndPinnedLoginWorks() {
        val url = System.getenv("NETRA_TEST_CORE_URL")
        val user = System.getenv("NETRA_TEST_CORE_USER")
        val password = System.getenv("NETRA_TEST_CORE_PASSWORD")
        val printed = System.getenv("NETRA_TEST_CORE_PIN")
        assumeTrue(url != null && user != null && password != null && printed != null)
        val expected = SpkiPin.parse(printed!!)
        assertEquals(expected, FingerprintProbe.fetch(url!!))
        val client = CoreClient(url, expected)
        val tokens = client.login(user!!, password!!)
        assertEquals(4, client.assets(tokens.accessToken).getJSONObject("pagination").getInt("total"))
        client.logout(tokens.accessToken)
        val wrong = SpkiPin.parse("00".repeat(32))
        assertThrows(SSLException::class.java) { CoreClient(url, wrong).login(user, password) }
    }
}
