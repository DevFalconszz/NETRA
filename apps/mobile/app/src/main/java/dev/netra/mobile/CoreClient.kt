package dev.netra.mobile

import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.net.URL
import java.nio.charset.StandardCharsets
import java.util.UUID
import javax.net.ssl.HttpsURLConnection

/** Cliente somente leitura. TLS padrão do Android; sem bypass de certificado. */
class CoreClient(baseUrl: String) {
    private val base = CoreUrl.validate(baseUrl)

    class Failure(val status: Int) : Exception()

    private fun request(method: String, path: String, token: String? = null, body: JSONObject? = null): JSONObject {
        val connection = (URL(base + path).openConnection() as HttpsURLConnection).apply {
            requestMethod = method
            connectTimeout = 10_000
            readTimeout = 10_000
            instanceFollowRedirects = false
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
            if (status !in 200..299) throw Failure(status)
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

    fun login(username: String, password: String): String {
        val response = request("POST", "/auth/login", body = JSONObject().put("username", username).put("password", password))
        val token = response.getString("access_token")
        require(token.matches(Regex("[A-Za-z0-9_-]{1,512}"))) { "Resposta de autenticação inválida." }
        return token
    }

    fun assets(token: String) = request("GET", "/assets?limit=50", token)
    fun incidents(token: String) = request("GET", "/incidents?limit=50", token)
    fun dashboard(token: String): Dashboard {
        // Liveness é apenas o estado do processo, não a saúde da instalação.
        val responding = try { request("GET", "/health").optString("status") == "ok" } catch (_: Exception) { false }
        val assets = request("GET", "/assets?limit=200", token)
        val openIncidents = request("GET", "/incidents?limit=200&status=open", token)
        return Dashboard.from(responding, assets, openIncidents)
    }
    fun asset(token: String, id: String) = request("GET", "/assets/${UUID.fromString(id)}", token)
    fun latestMetrics(token: String, id: String) = request("GET", "/assets/${UUID.fromString(id)}/metrics/latest", token)
    fun incident(token: String, id: String) = request("GET", "/incidents/${UUID.fromString(id)}", token)
    fun logout(token: String) { request("POST", "/auth/logout", token) }
}
