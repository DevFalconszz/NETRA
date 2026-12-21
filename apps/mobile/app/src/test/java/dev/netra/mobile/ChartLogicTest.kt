package dev.netra.mobile

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class ChartLogicTest {
    private val id1 = "11111111-1111-4111-8111-111111111111"
    private val id2 = "22222222-2222-4222-8222-222222222222"

    @Test fun radarPlacementIsStableAndOrdersRingsByAttention() {
        val a = RadarLayout.place(id1, "down"); val b = RadarLayout.place(id1, "down")
        assertEquals(a, b)
        fun r(p: RadarLayout.Point) = Math.hypot(p.x.toDouble(), p.y.toDouble())
        assertTrue(r(RadarLayout.place(id1, "down")) < r(RadarLayout.place(id1, "degraded")))
        assertTrue(r(RadarLayout.place(id1, "degraded")) < r(RadarLayout.place(id1, "healthy")))
        listOf("down", "degraded", "healthy", "x").forEach { assertTrue(r(RadarLayout.place(id2, it)) <= 0.95 + 1e-6) }
    }

    @Test fun nearestRespectsMaxDistance() {
        val points = listOf(RadarLayout.Point(0.5f, 0f), RadarLayout.Point(-0.5f, 0f))
        assertEquals(1, RadarLayout.nearest(points, -0.45f, 0.02f, 0.1f))
        assertEquals(-1, RadarLayout.nearest(points, 0f, 0.8f, 0.1f))
        assertEquals(-1, RadarLayout.nearest(emptyList(), 0f, 0f, 1f))
    }

    @Test fun boundsAndNearestByTime() {
        assertEquals(9.0 to 11.0, ChartMath.bounds(listOf(10.0, 10.0)))
        val (low, high) = ChartMath.bounds(listOf(0.0, 100.0))
        assertTrue(low < 0 && high > 100)
        assertThrows(IllegalArgumentException::class.java) { ChartMath.bounds(emptyList()) }
        val times = listOf(0L, 100L, 1000L)
        assertEquals(0, ChartMath.nearestByTime(times, 0f))
        assertEquals(1, ChartMath.nearestByTime(times, 0.1f))
        assertEquals(2, ChartMath.nearestByTime(times, 5f))
        assertEquals(-1, ChartMath.nearestByTime(emptyList(), 0.5f))
    }

    @Test fun formatsUnits() {
        assertEquals("12,5 %", ChartMath.format(12.5, "percent"))
        assertEquals("3,0 ms", ChartMath.format(3.0, "milliseconds"))
        assertEquals("2,0 h", ChartMath.format(7200.0, "seconds"))
        assertEquals("45 s", ChartMath.format(45.0, "seconds"))
    }

    @Test fun seriesParsingSortsAndRejectsBadValues() {
        val json = JSONObject("""{"unit":"percent","samples":[
            {"captured_at":"2026-01-01T00:10:00Z","value":2.0},{"captured_at":"2026-01-01T00:00:00+00:00","value":1.0}]}""")
        val series = MetricSeries.parse(json)
        assertEquals(listOf(1.0, 2.0), series.values)
        assertTrue(series.times[0] < series.times[1])
        assertTrue(MetricSeries.parse(JSONObject("""{"unit":"percent","samples":[]}""")).isEmpty)
        assertThrows(Exception::class.java) {
            MetricSeries.parse(JSONObject("""{"unit":"percent","samples":[{"captured_at":"ontem","value":1}]}"""))
        }
    }

    @Test fun dashboardKeepsOnlyBriefsWithValidIds() {
        val assets = JSONObject("""{"data":[{"id":"$id1","name":"SW","status":"down"},{"id":"x","name":"ruim","status":"healthy"}],"pagination":{"total":2}}""")
        val incidents = JSONObject("""{"data":[{"id":"$id2","title":"Queda","severity":"high","opened_at":"t"}],"pagination":{"total":1}}""")
        val summary = Dashboard.from(true, assets, incidents)
        assertEquals(1, summary.assetBriefs.size)
        assertEquals("SW", summary.assetBriefs[0].name)
        assertEquals("Queda", summary.incidentBriefs[0].title)
        assertEquals(2, summary.sampled) // contagem por estado continua usando toda a amostra
    }

    @Test fun metricLabels() {
        assertEquals("Latência", DisplayLabels.metric("latency"))
        assertEquals("zzz", DisplayLabels.metric("zzz"))
    }
}
