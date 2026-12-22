package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Opt-in: o processo Python de teste cria Core e credenciais descartáveis. */
class CoreIntegrationTest {
    @Test fun syntheticCoreLoginReadAndLogout() {
        val url = System.getenv("NETRA_TEST_CORE_URL")
        val username = System.getenv("NETRA_TEST_CORE_USER")
        val password = System.getenv("NETRA_TEST_CORE_PASSWORD")
        assumeTrue(url != null && username != null && password != null)
        val client = CoreClient(url!!)
        val initial = client.login(username!!, password!!)
        val token = initial.accessToken
        val dashboard = client.dashboard(token)
        assertEquals(true, dashboard.coreResponding)
        assertEquals(4, dashboard.assetTotal)
        assertEquals(4, dashboard.sampled)
        assertEquals(1, dashboard.openIncidents)
        assertEquals(1, dashboard.incidentSampled)
        assertEquals(1, dashboard.critical)
        assertEquals(1, dashboard.unknown)
        // Integrações sem configuração: estado explícito, nunca "saudável".
        assertEquals(mapOf("unifi" to "not_configured", "pfsense" to "not_configured"), dashboard.integrations)
        val network = client.networkSnapshot(token)
        assertEquals("unknown", network.linkOverall)
        assertEquals(true, network.gateways.isEmpty() && network.pfsense == null && network.unifi == null)
        assertEquals("not_configured", client.unifiClients(token).getString("state"))
        // Controle: padrão somente leitura; o Core recusa a ação e o app lê o motivo do envelope de erro.
        val control = network.actions!!
        assertEquals(false, control.interactive)
        assertEquals(true, control.actions.isNotEmpty() && control.actions.none { it.enabled })
        val denied = assertThrows(CoreClient.Failure::class.java) { client.previewAction(token, "pfsense.wol.send", mapOf("mac" to "aa:bb:cc:dd:ee:01", "interface" to "lan")) }
        assertEquals(403, denied.status); assertEquals("actions_disabled", denied.code); assertEquals(true, denied.serverMessage!!.contains("somente leitura"))
        assertEquals(4, client.assets(token).getJSONObject("pagination").getInt("total"))
        assertEquals(1, client.assets(token, query = "SW-CORE").getJSONObject("pagination").getInt("total"))
        assertEquals(0, client.assets(token, offset = 50).getJSONArray("data").length())
        assertEquals(3, client.incidents(token).getJSONObject("pagination").getInt("total"))
        assertEquals(1, client.incidents(token, offset = 2).getJSONArray("data").length())
        val id = "11111111-1111-4111-8111-111111111111"
        assertEquals(id, client.asset(token, id).getString("id"))
        assertEquals(true, client.latestMetrics(token, id).getJSONObject("metrics").length() > 0)
        assertEquals(2, client.incident(token, "66666666-6666-4666-8666-666666666662").getJSONArray("events").length())
        val rotated = client.refresh(initial.refreshToken)
        val failure = assertThrows(CoreClient.Failure::class.java) { client.assets(token) }
        assertEquals(401, failure.status)
        assertEquals(4, client.assets(rotated.accessToken).getJSONObject("pagination").getInt("total"))
        client.logout(rotated.accessToken)
        assertEquals(401, assertThrows(CoreClient.Failure::class.java) { client.assets(rotated.accessToken) }.status)
    }
}
