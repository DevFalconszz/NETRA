package dev.netra.mobile

import org.json.JSONObject

/** Core conhecido: endereço e identidade (chave pública) já confirmada pelo operador. Nunca guarda credenciais. */
class CoreProfile(val url: String, val pin: SpkiPin?)

object ProfileCodec {
    fun encode(profile: CoreProfile): ByteArray {
        CoreUrl.validate(profile.url)
        val json = JSONObject().put("v", 1).put("url", profile.url)
        profile.pin?.let { json.put("pin", it.display()) }
        return json.toString().toByteArray(Charsets.UTF_8)
    }

    fun decode(bytes: ByteArray): CoreProfile {
        val json = JSONObject(String(bytes, Charsets.UTF_8))
        require(json.getInt("v") == 1) { "Versão desconhecida." }
        val pin = if (json.has("pin")) SpkiPin.parse(json.getString("pin")) else null
        return CoreProfile(CoreUrl.validate(json.getString("url")), pin)
    }
}

/** Persistência cifrada do perfil; qualquer falha de leitura descarta o que estava salvo (o operador reconfirma). */
class VaultProfileStore(private val vault: Vault, private val storage: BlobStorage) {
    fun save(profile: CoreProfile) {
        val plain = ProfileCodec.encode(profile)
        try { storage.write(vault.seal(plain)) } finally { plain.fill(0) }
    }

    fun load(): CoreProfile? {
        val blob = try { storage.read() } catch (_: Exception) { null } ?: return null
        return try {
            val plain = vault.open(blob)
            try { ProfileCodec.decode(plain) } finally { plain.fill(0) }
        } catch (_: Exception) {
            clear()
            null
        }
    }

    fun clear() { try { storage.delete() } catch (_: Exception) { /* nada a apagar */ } }
}
