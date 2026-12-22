package dev.netra.mobile

import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.net.URL
import java.net.URLEncoder
import java.nio.charset.StandardCharsets
import java.util.UUID
import javax.net.ssl.HttpsURLConnection

/** Cliente somente leitura. TLS padrão do Android; sem bypass de certificado. */
class CoreClient(baseUrl: String, private val pin: SpkiPin? = null) {
    private val base = CoreUrl.validate(baseUrl)

    private val pinnedFactory by lazy { pin?.let(PinnedTls::socketFactory) }

    /** Endereço normalizado e validado. */
    val baseUrl: String get() = base

    /** [code] e [serverMessage] vêm do envelope de erro do próprio Core (texto seguro, sem dados da rede). */
    class Failure(val status: Int, val code: String? = null, val serverMessage: String? = null) : Exception()

    private fun request(method: String, path: String, token: String? = null, body: JSONObject? = null): JSONObject {
        val connection = (URL(base + path).openConnection() as HttpsURLConnection).apply {
            requestMethod = method
            connectTimeout = 10_000
            readTimeout = 10_000
            instanceFollowRedirects = false
            // Com identidade fixada, só a chave confirmada vale; sem ela, valida pela CA do sistema.
            pinnedFactory?.let { sslSocketFactory = it; hostnameVerifier = PinnedTls.hostnameVerifier }
            setRequestProperty("Accept", "application/json")
            if (token != null) setRequestProperty("Authorization", "Bearer $token")
            if (body != null) {
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
            }
        }
        try {
            if (body != null) connection.outputStream.use { it.write(body.toString().toByteArray(StandardCharsets.UTF_8)) }
            val status = connection.responseCode
            if (status !in 200..299) throw errorOf(connection, status)
            if (status == 204) return JSONObject()
            val bytes = ByteArrayOutputStream()
            connection.inputStream.use { stream ->
                val buffer = ByteArray(8192)
                while (true) {
                    val size = stream.read(buffer)
                    if (size < 0) break
                    if (bytes.size() + size > 1_048_576) throw Failure(0)
                    bytes.write(buffer, 0, size)
                }
            }
            return JSONObject(bytes.toString("UTF-8"))
        } finally {
            connection.disconnect()
        }
    }

    private fun errorOf(connection: HttpsURLConnection, status: Int): Failure {
        val error = try {
            connection.errorStream?.use { stream ->
                val bytes = stream.readNBytes(4096)
                JSONObject(String(bytes, StandardCharsets.UTF_8)).optJSONObject("error")
            }
        } catch (_: Exception) { null }
        return Failure(status, error?.optString("code")?.take(60)?.ifBlank { null }, error?.optString("message")?.take(240)?.ifBlank { null })
    }

    private fun tokens(response: JSONObject): SessionTokens {
        val access = response.getString("access_token")
        val refresh = response.getString("refresh_token")
        val pattern = Regex("[A-Za-z0-9_-]{1,512}")
        require(access.matches(pattern) && refresh.matches(pattern) && access != refresh) { "Resposta de autenticação inválida." }
        return SessionTokens(access, refresh)
    }

    fun login(username: String, password: String): SessionTokens {
        val response = request("POST", "/auth/login", body = JSONObject().put("username", username).put("password", password))
        return tokens(response)
    }

    fun refresh(token: String): SessionTokens =
        tokens(request("POST", "/auth/refresh", body = JSONObject().put("refresh_token", token)))

    fun assets(token: String, offset: Int = 0, query: String = ""): JSONObject {
        require(offset >= 0 && query.length <= 120) { "Filtro ou página inválidos." }
        val page = if (offset == 0) "" else "&offset=$offset"
        val filter = if (query.isEmpty()) "" else "&q=${URLEncoder.encode(query, "UTF-8")}"
        return request("GET", "/assets?limit=50$page$filter", token)
    }
    fun incidents(token: String, offset: Int = 0): JSONObject {
        require(offset >= 0) { "Página inválida." }
        val page = if (offset == 0) "" else "&offset=$offset"
        return request("GET", "/incidents?limit=50$page", token)
    }
    fun dashboard(token: String): Dashboard {
        // Liveness é apenas o estado do processo, não a saúde da instalação.
        val responding = try { request("GET", "/health").optString("status") == "ok" } catch (_: Exception) { false }
        val assets = request("GET", "/assets?limit=200", token)
        val openIncidents = request("GET", "/incidents?limit=200&status=open", token)
        // Estado das integrações é opcional: sua falha não impede a visão geral.
        val integrations = try { NetworkSnapshot.states(request("GET", "/integrations", token)) } catch (_: Failure) { emptyMap() }
        return Dashboard.from(responding, assets, openIncidents).copy(integrations = integrations)
    }
    // Leitura do que o Core obtém de pfSense e UniFi; o app nunca fala com os equipamentos.
    fun networkSnapshot(token: String): NetworkSnapshot = NetworkSnapshot.from(
        request("GET", "/integrations", token), request("GET", "/integrations/link", token),
        request("GET", "/integrations/pfsense", token), request("GET", "/integrations/unifi", token),
        // Estado do controle é opcional: sua falha não impede a leitura da rede.
        try { request("GET", "/actions/status", token) } catch (_: Failure) { null })

    // Ações: o app envia o id de uma ação do catálogo e parâmetros; o Core valida tudo e decide se executa.
    fun previewAction(token: String, actionId: String, params: Map<String, Any>) =
        request("POST", "/actions/preview", token, JSONObject().put("action_id", actionId).put("params", JSONObject(params)))
    fun executeAction(token: String, previewId: String, password: String, confirmText: String?, idempotencyKey: String): JSONObject {
        val body = JSONObject().put("preview_id", previewId).put("password", password).put("idempotency_key", idempotencyKey)
        if (confirmText != null) body.put("confirm_text", confirmText)
        return request("POST", "/actions/execute", token, body)
    }
    fun actionExecution(token: String, id: String) = request("GET", "/actions/executions/${UUID.fromString(id)}", token)
    fun actionExecutions(token: String) = request("GET", "/actions/executions?limit=30", token)
    fun unifiClients(token: String) = request("GET", "/integrations/unifi/clients", token)
    fun integrationStates(token: String): Map<String, String> = NetworkSnapshot.states(request("GET", "/integrations", token))
    fun asset(token: String, id: String) = request("GET", "/assets/${UUID.fromString(id)}", token)
    fun latestMetrics(token: String, id: String) = request("GET", "/assets/${UUID.fromString(id)}/metrics/latest", token)
    fun metricSeries(token: String, id: String, metric: String, hours: Int): MetricSeries {
        require(metric in MetricSeries.KNOWN && hours in 1..168) { "Métrica ou janela inválidas." }
        val end = java.time.Instant.now()
        fun stamp(value: java.time.Instant) = URLEncoder.encode(value.toString(), "UTF-8")
        val query = "metric=$metric&from=${stamp(end.minusSeconds(hours * 3600L))}&to=${stamp(end)}&limit=240"
        return MetricSeries.parse(request("GET", "/assets/${UUID.fromString(id)}/metrics?$query", token))
    }
    fun incident(token: String, id: String) = request("GET", "/incidents/${UUID.fromString(id)}", token)
    fun logout(token: String) { request("POST", "/auth/logout", token) }
}
