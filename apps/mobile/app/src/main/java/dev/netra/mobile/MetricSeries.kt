package dev.netra.mobile

import org.json.JSONObject
import java.time.OffsetDateTime

/** Série histórica real de uma métrica (endpoint /assets/{id}/metrics). */
class MetricSeries(val unit: String, val times: List<Long>, val values: List<Double>) {
    val isEmpty get() = times.isEmpty()

    companion object {
        val KNOWN = listOf("cpu", "memory", "latency", "packet_loss", "uptime")

        fun parse(json: JSONObject): MetricSeries {
            val samples = json.getJSONArray("samples")
            require(samples.length() <= 1000) { "Série longa demais." }
            val rows = (0 until samples.length()).map {
                val item = samples.getJSONObject(it)
                val value = item.getDouble("value")
                require(value.isFinite()) { "Valor inválido." }
                OffsetDateTime.parse(item.getString("captured_at")).toInstant().toEpochMilli() to value
            }.sortedBy { it.first }
            return MetricSeries(json.getString("unit"), rows.map { it.first }, rows.map { it.second })
        }
    }
}
