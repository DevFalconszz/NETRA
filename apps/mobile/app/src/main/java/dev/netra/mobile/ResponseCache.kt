package dev.netra.mobile

import java.io.IOException
import javax.net.ssl.SSLException

/** Última leitura bem-sucedida por tela, só em memória: some ao sair da sessão ou fechar o app. */
class ResponseCache(private val maxEntries: Int = 40, private val maxAgeMillis: Long = 6 * 3_600_000L) {
    class Entry(val value: Any, val savedAt: Long)

    private val entries = object : LinkedHashMap<String, Entry>(16, 0.75f, true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<String, Entry>) = size > maxEntries
    }

    @Synchronized fun put(key: String, value: Any, now: Long) { entries[key] = Entry(value, now) }

    @Synchronized fun get(key: String, now: Long): Entry? {
        val entry = entries[key] ?: return null
        if (now - entry.savedAt !in 0..maxAgeMillis) { entries.remove(key); return null }
        return entry
    }

    @Synchronized fun clear() = entries.clear()

    companion object {
        /**
         * Só falta de rede justifica mostrar dado antigo. Erro de certificado/identidade (SSLException),
         * 401/403 ou resposta inválida nunca usam o cache.
         */
        fun mayServeStale(error: Throwable): Boolean = error is IOException && error !is SSLException
    }
}
