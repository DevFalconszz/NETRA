package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.util.UUID

/** Opt-in: scripts/test_actions_e2e.py sobe um Core real e equipamentos falsos. */
class ActionsE2EIntegrationTest {
    private val device = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"

    @Test fun actionsEndToEnd() {
        val url = System.getenv("NETRA_TEST_CORE_URL")
        assumeTrue(url != null && System.getenv("NETRA_TEST_ACTIONS_E2E") == "1")
        val client = CoreClient(url!!)
        val password = System.getenv("NETRA_TEST_CORE_PASSWORD")
        val token = client.login(System.getenv("NETRA_TEST_CORE_USER"), password).accessToken

        val control = client.networkSnapshot(token).actions!!
        assertTrue(control.interactive)
        assertNotNull(control.usable("pfsense.wol.send")); assertNotNull(control.usable("unifi.device.restart"))
        assertNull(control.usable("pfsense.system.reboot"))               // não habilitada neste Core
        assertEquals("actions_disabled", assertThrows(CoreClient.Failure::class.java) {
            client.previewAction(token, "pfsense.system.reboot", emptyMap()) }.code)

        // Wake-on-LAN (T1): senha errada é negada sem escrever; a certa envia.
        val mac = "aa:bb:cc:dd:ee:01"
        val wol = PreviewView.parse(client.previewAction(token, "pfsense.wol.send", mapOf("mac" to mac, "interface" to "lan")))
        assertTrue(wol.ok && !wol.typed && wol.previewId != null)
        val key = UUID.randomUUID().toString()
        assertEquals("reauth_failed", assertThrows(CoreClient.Failure::class.java) {
            client.executeAction(token, wol.previewId!!, "senha-errada", null, key) }.code)
        val sent = ExecutionView.parse(client.executeAction(token, wol.previewId!!, password, null, key))
        assertEquals("sent", sent.status)
        // Repetir a mesma chave devolve o mesmo resultado, sem executar de novo (idempotência).
        assertEquals(sent.id, ExecutionView.parse(client.executeAction(token, "qualquer-preview-123", password, null, key)).id)

        // Serviço do pfSense (T1, com verificação em segundo plano).
        val service = PreviewView.parse(client.previewAction(token, "pfsense.service.restart", mapOf("service" to "unbound")))
        assertTrue(service.ok && service.unvalidated != null)
        val svc = ExecutionView.parse(client.executeAction(token, service.previewId!!, password, null, UUID.randomUUID().toString()))
        assertEquals("verified", waitForFinal(client, token, svc.id, verified = true))

        // Reinício de dispositivo UniFi (T2): exige digitar o nome do alvo; verificação reconhece o uptime reiniciado.
        val restart = PreviewView.parse(client.previewAction(token, "unifi.device.restart", mapOf("device_id" to device)))
        assertTrue(restart.ok && restart.typed); assertEquals("SW-CORE-EXEMPLO", restart.targetLabel)
        assertEquals("confirmation_mismatch", assertThrows(CoreClient.Failure::class.java) {
            client.executeAction(token, restart.previewId!!, password, "sw-core-exemplo", UUID.randomUUID().toString()) }.code)
        val done = ExecutionView.parse(client.executeAction(token, restart.previewId!!, password, "SW-CORE-EXEMPLO", UUID.randomUUID().toString()))
        assertEquals("verified", waitForFinal(client, token, done.id, verified = true))

        val history = client.actionExecutions(token).getJSONArray("data")
        assertEquals(3, history.length())                                  // a senha errada e a confirmação errada não geram execução
    }

    private fun waitForFinal(client: CoreClient, token: String, id: String, verified: Boolean): String {
        val deadline = System.currentTimeMillis() + 40_000
        while (System.currentTimeMillis() < deadline) {
            val view = ExecutionView.parse(client.actionExecution(token, id))
            if (view.finished(verified)) return view.status
            Thread.sleep(1000)
        }
        return "timeout"
    }
}
