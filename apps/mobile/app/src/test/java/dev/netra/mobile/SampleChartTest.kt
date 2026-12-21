package dev.netra.mobile

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class SampleChartTest {
    @Test fun chartsUseOnlyReceivedSampleIncludingUnknownValues() {
        val assets = JSONObject("""{"data":[{"status":"healthy"},{"status":"future"}],"pagination":{"total":12}}""")
        val incidents = JSONObject("""{"data":[{"severity":"critical"},{}],"pagination":{"total":8}}""")
        val dashboard = Dashboard.from(true, assets, incidents)
        val assetChart = SampleChart.assets(dashboard)
        assertEquals(2, assetChart.sampleSize)
        assertEquals(12, assetChart.total)
        assertEquals(listOf(1, 0, 0, 0, 1), assetChart.rows.map { it.count })
        assertEquals(listOf(1, 0, 0, 0, 1), SampleChart.incidents(dashboard).rows.map { it.count })
    }

    @Test fun emptySampleIsNotInferredToBeHealthy() {
        val chart = SampleChart("Teste", 0, 5, listOf(ChartRow("Saudáveis", 0)))
        assertEquals(0, chart.sampleSize)
        assertEquals(5, chart.total)
    }

    @Test fun inconsistentAndNegativeValuesAreRejected() {
        assertThrows(IllegalArgumentException::class.java) { SampleChart("Teste", 1, 2, listOf(ChartRow("x", 0))) }
        assertThrows(IllegalArgumentException::class.java) { SampleChart("Teste", 0, 0, listOf(ChartRow("x", -1))) }
        assertThrows(IllegalArgumentException::class.java) { SampleChart("Teste", 2, 1, listOf(ChartRow("x", 2))) }
    }
}
