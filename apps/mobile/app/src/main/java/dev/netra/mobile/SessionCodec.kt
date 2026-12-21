package dev.netra.mobile

import org.json.JSONObject

/** Serialização mínima e validada; rejeita qualquer valor que a rede não poderia ter produzido. */
object SessionCodec {
    private val token = Regex("[A-Za-z0-9_-]{1,512}")

    fun encode(url: String, tokens: SessionTokens, pin: SpkiPin? = null): ByteArray {
        CoreUrl.validate(url)
        require(tokens.accessToken.matches(token) && tokens.refreshToken.matches(token)) { "Tokens inválidos." }
        val json = JSONObject().put("v", 2).put("url", url).put("access", tokens.accessToken).put("refresh", tokens.refreshToken)
        pin?.let { json.put("pin", it.display()) }
        return json.toString().toByteArray(Charsets.UTF_8)
    }

    fun decode(bytes: ByteArray): StoredSession {
        val json = JSONObject(String(bytes, Charsets.UTF_8))
        require(json.getInt("v") in 1..2) { "Versão desconhecida." }
        val access = json.getString("access")
        val refresh = json.getString("refresh")
        require(access.matches(token) && refresh.matches(token) && access != refresh) { "Tokens inválidos." }
        val pin = if (json.has("pin")) SpkiPin.parse(json.getString("pin")) else null
        return StoredSession(CoreUrl.validate(json.getString("url")), SessionTokens(access, refresh), pin)
    }
}
