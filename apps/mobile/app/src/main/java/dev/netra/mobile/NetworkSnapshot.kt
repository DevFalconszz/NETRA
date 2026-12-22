package dev.netra.mobile

import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

/** Leitura tolerante do que o Core entrega sobre pfSense e UniFi. Ausente ou inesperado vira nulo, nunca zero. */
class Gateway(val name: String, val status: String, val latencyMs: Double?, val lossPercent: Double?)
class PfInterface(val name: String, val up: Boolean)
class PfService(val name: String, val running: Boolean?, val enabled: Boolean?)
class UnifiDevice(val id: String?, val name: String, val model: String?, val state: String, val firmware: String?, val updatable: Boolean?,
                  val cpu: Double?, val memory: Double?)

class PfSenseView(val version: String?, val cpu: Double?, val memory: Double?, val temperature: Double?, val uptimeSeconds: Double?,
                  val interfaces: List<PfInterface>, val services: List<PfService>)

class UnifiView(val version: String?, val site: String, val devices: List<UnifiDevice>, val devicesTotal: Int,
                val clientsTotal: Int, val wired: Int, val wireless: Int)

class NetworkSnapshot(
    val states: Map<String, String>,
    val linkState: String, val linkOverall: String, val gateways: List<Gateway>,
    val pfsense: PfSenseView?, val unifi: UnifiView?, val actions: ActionsStatus? = null,
) {
    companion object {
        private fun num(o: JSONObject, key: String): Double? =
            if (o.isNull(key) || !o.has(key)) null else (o.opt(key) as? Number)?.toDouble()?.takeIf { it.isFinite() }

        private fun str(o: JSONObject, key: String): String? = if (o.isNull(key)) null else (o.opt(key) as? String)?.takeIf { it.isNotBlank() }

        private fun <T> list(array: JSONArray?, map: (JSONObject) -> T): List<T> =
            if (array == null) emptyList() else (0 until array.length()).mapNotNull { array.optJSONObject(it)?.let(map) }

        fun gateway(o: JSONObject) = Gateway(str(o, "name") ?: "Gateway", o.optString("status", "unknown"), num(o, "latency_ms"), num(o, "loss_percent"))

        fun states(response: JSONObject): Map<String, String> =
            list(response.optJSONArray("data")) { it.optString("name") to it.optString("state") }.filter { it.first.isNotEmpty() }.toMap()

        fun pfsense(response: JSONObject): PfSenseView? {
            val data = response.optJSONObject("data") ?: return null
            val system = data.optJSONObject("system") ?: JSONObject()
            return PfSenseView(
                str(response, "version"), num(system, "cpu_percent"), num(system, "memory_percent"), num(system, "temperature_c"),
                num(system, "uptime_seconds"),
                list(data.optJSONArray("interfaces")) { PfInterface(str(it, "name") ?: "Interface", it.optString("status") == "up") },
                list(data.optJSONArray("services")) {
                    PfService(str(it, "name") ?: "serviço", it.opt("running") as? Boolean, it.opt("enabled") as? Boolean)
                },
            )
        }

        fun unifi(response: JSONObject): UnifiView? {
            val data = response.optJSONObject("data") ?: return null
            val clients = data.optJSONObject("clients") ?: JSONObject()
            return UnifiView(
                str(response, "version"), str(data, "site_name") ?: "Site",
                list(data.optJSONArray("devices")) {
                    UnifiDevice(str(it, "id"), str(it, "name") ?: "Dispositivo", str(it, "model"), it.optString("state", "unknown"), str(it, "firmware"),
                        it.opt("firmware_updatable") as? Boolean, num(it, "cpu_percent"), num(it, "memory_percent"))
                },
                data.optInt("devices_total", 0), clients.optInt("total", 0), clients.optInt("wired", 0), clients.optInt("wireless", 0),
            )
        }

        fun from(integrations: JSONObject, link: JSONObject, pfsense: JSONObject, unifi: JSONObject, actions: JSONObject? = null) = NetworkSnapshot(
            states(integrations), link.optString("state", "bad_response"), link.optString("overall", "unknown"),
            list(link.optJSONArray("gateways"), ::gateway), pfsense(pfsense), unifi(unifi), ActionsStatus.parse(actions),
        )
    }
}

/** Textos exibidos; valores desconhecidos nunca aparecem como saudáveis. */
object NetworkLabels {
    private val pt = Locale.forLanguageTag("pt-BR")

    fun state(value: String?): String = when (value) {
        "connected" -> "Conectado"
        "not_configured" -> "Não configurado"
        "credential_rejected" -> "Credencial recusada"
        "identity_changed" -> "Identidade do equipamento mudou"
        "unsupported_version" -> "Versão não suportada"
        "unreachable" -> "Inalcançável"
        "bad_response" -> "Resposta inesperada"
        "vault_error" -> "Cofre do Core indisponível"
        else -> "Desconhecido"
    }

    fun overall(value: String?): String = when (value) {
        "ok" -> "Link sem falhas nos gateways"
        "degraded" -> "Link degradado"
        "down" -> "Gateway fora do ar"
        else -> "Sem dados do link"
    }

    fun gateway(value: String?): String = when (value) {
        "online" -> "Online"
        "down" -> "Fora do ar"
        "degraded" -> "Degradado"
        else -> "Desconhecido"
    }

    fun device(value: String?): String = when (value) {
        "online" -> "Online"
        "offline" -> "Offline"
        "other" -> "Em transição"
        else -> "Desconhecido"
    }

    fun latency(value: Double?): String = if (value == null) "sem medição" else String.format(pt, "%.1f ms", value)
    fun loss(value: Double?): String = if (value == null) "perda desconhecida" else String.format(pt, "%.1f %% de perda", value)
    fun percent(value: Double?): String = if (value == null) "—" else String.format(pt, "%.0f %%", value)

    fun uptime(seconds: Double?): String {
        if (seconds == null || seconds < 0) return "—"
        val total = seconds.toLong()
        val days = total / 86_400
        val hours = total % 86_400 / 3_600
        return when {
            days > 0 -> "$days d $hours h"
            hours > 0 -> "$hours h ${total % 3_600 / 60} min"
            else -> "${total / 60} min"
        }
    }
}
