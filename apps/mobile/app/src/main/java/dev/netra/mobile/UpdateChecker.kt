package dev.netra.mobile

import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.net.URL
import java.security.MessageDigest
import javax.net.ssl.HttpsURLConnection

/** Release do aplicativo no GitHub oficial, com tudo que é preciso para baixar e conferir o APK. */
class AppRelease(val version: String, val tag: String, val notes: String, val pageUrl: String, val apkName: String,
                 val apkUrl: String, val apkSize: Long, val sumsUrl: String)

object Versions {
    private val tag = Regex("v?(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})(-[a-z0-9.]{1,20})?")

    fun parse(text: String): Triple<Int, Int, Int>? =
        tag.matchEntire(text)?.groupValues?.let { Triple(it[1].toInt(), it[2].toInt(), it[3].toInt()) }

    private fun order(v: Triple<Int, Int, Int>) = v.first * 1_000_000L + v.second * 1_000L + v.third

    /** Só versão **mais nova**: igual, mais antiga ou ilegível nunca é oferecida. */
    fun isNewer(candidate: String, current: String): Boolean {
        val new = parse(candidate) ?: return false
        val old = parse(current) ?: return false
        return order(new) > order(old)
    }
}

object UpdatePolicy {
    const val REPO = "DevFalconszz/NETRA"
    const val API = "https://api.github.com"
    const val SUMS = "SHA256SUMS.txt"
    const val MAX_JSON = 1_000_000
    const val MAX_APK = 200L * 1024 * 1024
    const val CHECK_INTERVAL_MS = 6 * 3_600_000L

    /** Somente HTTPS e somente GitHub (e o CDN de arquivos dele); vale também para cada redirecionamento. */
    fun allowedUrl(url: String): Boolean = try {
        val parsed = URL(url)
        parsed.protocol == "https" && parsed.userInfo == null &&
            (parsed.host == "api.github.com" || parsed.host == "github.com" || parsed.host.endsWith(".githubusercontent.com"))
    } catch (_: Exception) { false }

    fun parseSums(text: String, name: String): String? = text.lineSequence().mapNotNull { line ->
        Regex("([0-9a-fA-F]{64})\\s+\\*?(\\S+)").matchEntire(line.trim())?.takeIf { it.groupValues[2] == name }?.groupValues?.get(1)?.lowercase()
    }.firstOrNull()

    fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) { val read = input.read(buffer); if (read < 0) break; digest.update(buffer, 0, read) }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}

/** Falha esperada, com mensagem segura para exibir. */
class UpdateException(val code: String, message: String) : Exception(message)

/** Escolhe a release mais nova **completa** (APK + soma já anexados). [fetch] devolve o corpo de uma URL permitida. */
class UpdateChecker(private val fetch: (String, Int) -> ByteArray, private val repo: String = UpdatePolicy.REPO,
                    private val api: String = UpdatePolicy.API) {
    fun latest(current: String): AppRelease? {
        val body = String(fetch("$api/repos/$repo/releases?per_page=15", UpdatePolicy.MAX_JSON), Charsets.UTF_8)
        val releases = try { JSONArray(body) } catch (_: Exception) { throw UpdateException("invalid_response", "Resposta inesperada do GitHub.") }
        var best: AppRelease? = null
        for (i in 0 until releases.length()) {
            val item = releases.optJSONObject(i) ?: continue
            if (item.optBoolean("draft")) continue
            val tag = item.optString("tag_name")
            if (Versions.parse(tag) == null) continue
            val prefix = "https://github.com/$repo/releases/download/$tag/"
            var apk: JSONObject? = null
            var sums: JSONObject? = null
            val assets = item.optJSONArray("assets") ?: continue
            for (j in 0 until assets.length()) {
                val asset = assets.optJSONObject(j) ?: continue
                if (asset.optString("state", "uploaded") != "uploaded") continue
                val name = asset.optString("name")
                val url = asset.optString("browser_download_url")
                if (!url.startsWith(prefix) || !UpdatePolicy.allowedUrl(url)) continue
                if (name == UpdatePolicy.SUMS) sums = asset
                else if (apk == null && name.startsWith("NETRA-") && name.endsWith(".apk") && !name.contains("/")) apk = asset
            }
            val apkAsset = apk ?: continue
            val sumsAsset = sums ?: continue
            val size = apkAsset.optLong("size", -1)
            if (size <= 0 || size > UpdatePolicy.MAX_APK) continue
            val candidate = AppRelease(tag.removePrefix("v"), tag, item.optString("body").take(1200), item.optString("html_url"),
                apkAsset.getString("name"), apkAsset.getString("browser_download_url"), size, sumsAsset.getString("browser_download_url"))
            if (best == null || Versions.isNewer(candidate.tag, best.tag)) best = candidate
        }
        return best?.takeIf { Versions.isNewer(it.tag, current) }
    }
}

/** HTTPS restrito ao GitHub, com redirecionamentos validados um a um, limite de tamanho e tempo. */
object GithubHttp {
    private fun open(url: String): HttpsURLConnection {
        var target = url
        repeat(5) {
            if (!UpdatePolicy.allowedUrl(target)) throw UpdateException("url_refused", "Endereço de atualização não permitido.")
            val connection = (URL(target).openConnection() as HttpsURLConnection).apply {
                instanceFollowRedirects = false
                connectTimeout = 15_000
                readTimeout = 20_000
                setRequestProperty("User-Agent", "NETRA-Updater")
                setRequestProperty("Accept", "application/vnd.github+json")
            }
            when (connection.responseCode) {
                in 300..399 -> { target = connection.getHeaderField("Location") ?: throw UpdateException("bad_redirect", "Redirecionamento inválido."); connection.disconnect() }
                200 -> return connection
                403, 429 -> throw UpdateException("rate_limited", "O GitHub limitou as consultas. Tente mais tarde.")
                else -> throw UpdateException("http_error", "O GitHub respondeu com erro (${connection.responseCode}).")
            }
        }
        throw UpdateException("too_many_redirects", "Redirecionamentos demais.")
    }

    fun get(url: String, limit: Int): ByteArray = try {
        val connection = open(url)
        try {
            val data = connection.inputStream.use { it.readNBytes(limit + 1) }
            if (data.size > limit) throw UpdateException("too_large", "Resposta grande demais.")
            data
        } finally { connection.disconnect() }
    } catch (error: UpdateException) { throw error } catch (_: IOException) { throw UpdateException("offline", "Sem conexão com o GitHub.") }

    /** Baixa para [destination], exigindo exatamente [expected] bytes (o tamanho informado pela API). */
    fun download(url: String, destination: File, expected: Long, progress: (Int) -> Unit) {
        if (expected <= 0 || expected > UpdatePolicy.MAX_APK) throw UpdateException("bad_size", "Tamanho do pacote inválido.")
        try {
            val connection = open(url)
            try {
                var received = 0L
                connection.inputStream.use { input -> destination.outputStream().use { output ->
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        val read = input.read(buffer)
                        if (read < 0) break
                        received += read
                        if (received > expected) throw UpdateException("too_large", "O arquivo é maior que o informado.")
                        output.write(buffer, 0, read)
                        progress((received * 100 / expected).toInt())
                    }
                } }
                if (received != expected) throw UpdateException("incomplete", "Download incompleto.")
            } finally { connection.disconnect() }
        } catch (error: UpdateException) { destination.delete(); throw error } catch (_: IOException) { destination.delete(); throw UpdateException("offline", "Sem conexão com o GitHub.") }
    }

}

/** Baixa o APK, confere o SHA-256 publicado na mesma release e devolve o arquivo pronto para o instalador do Android. */
object UpdateDownloader {
    fun fetch(release: AppRelease, folder: File, progress: (Int) -> Unit): File {
        folder.mkdirs()
        val target = File(folder, "netra-update.apk")
        target.delete()
        val sums = String(GithubHttp.get(release.sumsUrl, 100_000), Charsets.UTF_8)
        val expected = UpdatePolicy.parseSums(sums, release.apkName)
            ?: throw UpdateException("no_checksum", "A release não traz a soma de verificação do APK. Nada foi instalado.")
        GithubHttp.download(release.apkUrl, target, release.apkSize, progress)
        if (UpdatePolicy.sha256(target) != expected) {
            target.delete()
            throw UpdateException("checksum_mismatch", "A soma de verificação NÃO confere: o arquivo foi alterado ou corrompido. Nada foi instalado.")
        }
        return target
    }
}
