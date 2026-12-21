package dev.netra.mobile

import org.json.JSONObject
import java.util.UUID

class AssetBrief(val id: String, val name: String, val status: String)
class IncidentBrief(val id: String, val title: String, val severity: String, val openedAt: String)

private fun validId(value: String) = runCatching { UUID.fromString(value).toString() }.getOrNull()

/** Resumo apenas da página recebida; não infere saúde de rede. */
data class Dashboard(
    val coreResponding: Boolean,
    val assetTotal: Int,
    val sampled: Int,
    val healthy: Int,
    val degraded: Int,
    val down: Int,
    val unknown: Int,
    val unrecognized: Int,
    val openIncidents: Int,
    val incidentSampled: Int,
    val critical: Int,
    val high: Int,
    val medium: Int,
    val low: Int,
    val unknownSeverity: Int,
    val assetBriefs: List<AssetBrief> = emptyList(),
    val incidentBriefs: List<IncidentBrief> = emptyList(),
    val integrations: Map<String, String> = emptyMap(),
) {
    companion object {
        fun from(coreResponding: Boolean, assets: JSONObject, incidents: JSONObject): Dashboard {
            val items = assets.getJSONArray("data")
            val total = assets.getJSONObject("pagination").getInt("total")
            val incidentItems = incidents.getJSONArray("data")
            val open = incidents.getJSONObject("pagination").getInt("total")
            require(total >= 0 && open >= 0 && items.length() <= total && incidentItems.length() <= open) { "Resumo inválido." }
            var healthy = 0
            var degraded = 0
            var down = 0
            var unknown = 0
            var unrecognized = 0
            for (i in 0 until items.length()) {
                when (items.getJSONObject(i).optString("status")) {
                    "healthy" -> healthy++
                    "degraded" -> degraded++
                    "down" -> down++
                    "unknown" -> unknown++
                    else -> unrecognized++
                }
            }
            var critical = 0
            var high = 0
            var medium = 0
            var low = 0
            var unknownSeverity = 0
            for (i in 0 until incidentItems.length()) {
                when (incidentItems.getJSONObject(i).optString("severity")) {
                    "critical" -> critical++
                    "high" -> high++
                    "medium" -> medium++
                    "low" -> low++
                    else -> unknownSeverity++
                }
            }
            val assetBriefs = (0 until items.length()).mapNotNull {
                val item = items.getJSONObject(it)
                validId(item.optString("id"))?.let { id -> AssetBrief(id, item.optString("name"), item.optString("status")) }
            }
            val incidentBriefs = (0 until incidentItems.length()).mapNotNull {
                val item = incidentItems.getJSONObject(it)
                validId(item.optString("id"))?.let { id ->
                    IncidentBrief(id, item.optString("title"), item.optString("severity"), item.optString("opened_at"))
                }
            }
            return Dashboard(coreResponding, total, items.length(), healthy, degraded, down, unknown, unrecognized,
                open, incidentItems.length(), critical, high, medium, low, unknownSeverity, assetBriefs, incidentBriefs)
        }
    }
}
