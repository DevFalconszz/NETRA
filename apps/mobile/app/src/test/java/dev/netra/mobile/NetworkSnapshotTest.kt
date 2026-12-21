package dev.netra.mobile

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class NetworkSnapshotTest {
    private val integrations = JSONObject("""{"data":[{"name":"unifi","state":"connected","version":"10.1.78","checked_at":"2026-12-21T12:00:00Z"},
        {"name":"pfsense","state":"credential_rejected","version":null,"checked_at":"2026-12-21T12:00:00Z"}]}""")
    private val link = JSONObject("""{"state":"connected","overall":"degraded","retrieved_at":"2026-12-21T12:00:00Z","gateways":[
        {"name":"WAN_EXEMPLO","status":"online","latency_ms":16.2,"loss_percent":0,"jitter_ms":null},
        {"name":"WAN2_EXEMPLO","status":"degraded","latency_ms":null,"loss_percent":null,"jitter_ms":null}]}""")
    private val pfsense = JSONObject("""{"state":"connected","version":"2.9.2","retrieved_at":"x","data":{"system":{"platform":"pfSense",
        "cpu_percent":7,"load_average":0.3,"memory_percent":22.5,"disk_percent":null,"temperature_c":null,"uptime_seconds":93784},
        "gateways":[],"interfaces":[{"name":"WAN","status":"up","in_bytes":1,"out_bytes":2,"errors":null},{"name":"LAN","status":"down","in_bytes":null,"out_bytes":null,"errors":null}],
        "services":[{"name":"dhcpd","enabled":true,"running":true},{"name":"unbound","enabled":true,"running":false},{"name":"x","enabled":null,"running":null}],"retrieved_at":"x"}}""")
    private val unifi = JSONObject("""{"state":"connected","version":"10.1.78","retrieved_at":"x","data":{"site_name":"Default","devices_total":2,"devices":[
        {"id":null,"name":"SW","model":"USW-24","state":"online","firmware":"7.1.0","firmware_updatable":true,"uptime_seconds":1,"cpu_percent":12.5,"memory_percent":null},
        {"id":null,"name":"AP","model":null,"state":"offline","firmware":null,"firmware_updatable":null,"uptime_seconds":null,"cpu_percent":null,"memory_percent":null}],
        "clients":{"total":3,"wired":1,"wireless":1,"other":1},"retrieved_at":"x"}}""")

    @Test fun parsesCoreResponsesKeepingMissingValuesNull() {
        val snap = NetworkSnapshot.from(integrations, link, pfsense, unifi)
        assertEquals(mapOf("unifi" to "connected", "pfsense" to "credential_rejected"), snap.states)
        assertEquals("degraded", snap.linkOverall)
        assertEquals(16.2, snap.gateways[0].latencyMs!!, 0.001)
        assertNull(snap.gateways[1].latencyMs)            // sem medição: nunca vira 0 ms
        val pf = snap.pfsense!!
        assertEquals("2.9.2", pf.version); assertEquals(7.0, pf.cpu!!, 0.001); assertNull(pf.temperature)
        assertEquals(listOf(true, false), pf.interfaces.map { it.up })
        assertEquals(listOf(true, false, null), pf.services.map { it.running })
        val u = snap.unifi!!
        assertEquals("Default", u.site); assertEquals(3, u.clientsTotal); assertEquals(2, u.devices.size)
        assertEquals(true, u.devices[0].updatable); assertNull(u.devices[1].updatable); assertNull(u.devices[0].memory)
    }

    @Test fun disconnectedIntegrationsHaveNoDataAndUnknownIsNeverHealthy() {
        val none = JSONObject("""{"state":"not_configured","version":null,"retrieved_at":"x","data":null}""")
        val off = JSONObject("""{"state":"not_configured","overall":"unknown","gateways":[],"retrieved_at":"x"}""")
        val snap = NetworkSnapshot.from(JSONObject("""{"data":[]}"""), off, none, none)
        assertNull(snap.pfsense); assertNull(snap.unifi); assertTrue(snap.gateways.isEmpty())
        assertEquals("Sem dados do link", NetworkLabels.overall(snap.linkOverall))
        assertEquals("Sem dados do link", NetworkLabels.overall("algo-novo"))
        assertEquals("Desconhecido", NetworkLabels.gateway("novo")); assertEquals("Desconhecido", NetworkLabels.device(null))
        assertEquals("Desconhecido", NetworkLabels.state("novo"))
    }

    @Test fun garbageFieldsDoNotCrash() {
        val weird = JSONObject("""{"state":"connected","version":5,"data":{"system":"x","interfaces":"y","services":[1,2],"gateways":null}}""")
        val pf = NetworkSnapshot.pfsense(weird)!!
        assertNull(pf.version); assertTrue(pf.interfaces.isEmpty() && pf.services.isEmpty())
        assertNull(NetworkSnapshot.unifi(JSONObject("""{"state":"x"}""")))
    }

    @Test fun formatsLatencyLossPercentAndUptime() {
        assertEquals("16,2 ms", NetworkLabels.latency(16.2)); assertEquals("sem medição", NetworkLabels.latency(null))
        assertEquals("0,0 % de perda", NetworkLabels.loss(0.0)); assertEquals("perda desconhecida", NetworkLabels.loss(null))
        assertEquals("—", NetworkLabels.percent(null)); assertEquals("23 %", NetworkLabels.percent(22.5))
        assertEquals("1 d 2 h", NetworkLabels.uptime(93784.0)); assertEquals("2 h 5 min", NetworkLabels.uptime(7500.0))
        assertEquals("45 min", NetworkLabels.uptime(2700.0)); assertEquals("—", NetworkLabels.uptime(null))
    }
}
