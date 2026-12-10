package dev.netra.mobile

import java.net.URI

/** Endereço explícito, HTTPS e sem credenciais ou parâmetros incorporados. */
object CoreUrl {
    fun validate(input: String): String {
        val uri = try { URI(input.trim()) } catch (_: Exception) { throw IllegalArgumentException("Endereço inválido.") }
        require(uri.scheme.equals("https", ignoreCase = true) && uri.host != null && uri.userInfo == null &&
            uri.rawQuery == null && uri.rawFragment == null && (uri.rawPath == "/api/v1" || uri.rawPath == "/api/v1/") &&
            (uri.port == -1 || uri.port in 1..65535)) { "Use HTTPS com o caminho /api/v1, sem credenciais na URL." }
        return uri.toASCIIString().trimEnd('/')
    }
}
