package dev.netra.mobile

import org.json.JSONObject

/** Serialização mínima e validada; rejeita qualquer valor que a rede não poderia ter produzido. */
object SessionCodec {
    private val token = Regex("[A-Za-z0-9_-]{1,512}")

    fun encode(url: String, tokens: SessionTokens): ByteArray {
        CoreUrl.validate(url)
        require(tokens.accessToken.matches(token) && tokens.refreshToken.matches(token)) { "Tokens inválidos." }
        return JSONObject().put("v", 1).put("url", url).put("access", tokens.accessToken)
            .put("refresh", tokens.refreshToken).toString().toByteArray(Charsets.UTF_8)
    }

    fun decode(bytes: ByteArray): StoredSession {
        val json = JSONObject(String(bytes, Charsets.UTF_8))
        require(json.getInt("v") == 1) { "Versão desconhecida." }
        val access = json.getString("access")
        val refresh = json.getString("refresh")
        require(access.matches(token) && refresh.matches(token) && access != refresh) { "Tokens inválidos." }
        return StoredSession(CoreUrl.validate(json.getString("url")), SessionTokens(access, refresh))
    }
}
