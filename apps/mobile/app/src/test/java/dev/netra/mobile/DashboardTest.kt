package dev.netra.mobile

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Test

class DashboardTest {
    @Test fun countsOnlyReceivedStatusesAndKeepsUnknownSeparate() {
        val assets = JSONObject("""{"data":[{"status":"healthy"},{"status":"degraded"},{"status":"down"},{"status":"unknown"},{"status":"new_value"},{}],"pagination":{"total":250}}""")
        val incidents = JSONObject("""{"data":[{"severity":"critical"},{"severity":"new_value"}],"pagination":{"total":3}}""")
        val summary = Dashboard.from(false, assets, incidents)
        assertFalse(summary.coreResponding)
        assertEquals(250, summary.assetTotal)
        assertEquals(6, summary.sampled)
        assertEquals(1, summary.healthy)
        assertEquals(1, summary.degraded)
        assertEquals(1, summary.down)
        assertEquals(1, summary.unknown)
        assertEquals(2, summary.unrecognized)
        assertEquals(3, summary.openIncidents)
        assertEquals(2, summary.incidentSampled)
        assertEquals(1, summary.critical)
        assertEquals(1, summary.unknownSeverity)
    }

    @Test fun emptyDataIsNotTreatedAsHealthy() {
        val assets = JSONObject("""{"data":[],"pagination":{"total":0}}""")
        val incidents = JSONObject("""{"data":[],"pagination":{"total":0}}""")
        val summary = Dashboard.from(true, assets, incidents)
        assertEquals(0, summary.sampled)
        assertEquals(0, summary.healthy)
        assertEquals(0, summary.openIncidents)
    }

    @Test fun rejectsInconsistentCounts() {
        val assets = JSONObject("""{"data":[{}],"pagination":{"total":0}}""")
        val incidents = JSONObject("""{"data":[],"pagination":{"total":0}}""")
        assertThrows(IllegalArgumentException::class.java) { Dashboard.from(true, assets, incidents) }
    }
}
