package dev.netra.mobile

/** Tokens opacos somente em memória; nunca use sua representação para logs. */
class SessionTokens(val accessToken: String, val refreshToken: String) {
    override fun toString(): String = "SessionTokens([REDACTED])"
}

class SessionExpired : Exception("Sessão encerrada; entre novamente.")

/** Serializa refresh e não reutiliza token após uma resposta perdida ou inválida. */
class VolatileSession(
    initial: SessionTokens,
    private val refresh: (String) -> SessionTokens,
    private val revoke: (String) -> Unit,
    /** Chamado a cada troca de tokens (novo par) ou perda da sessão (null), para persistência segura. */
    private val onChange: (SessionTokens?) -> Unit = {},
) {
    private var current: SessionTokens? = initial

    private fun update(tokens: SessionTokens?) {
        current = tokens
        onChange(tokens)
    }

    @Synchronized
    fun <T> read(operation: (String) -> T): T {
        val existing = current ?: throw SessionExpired()
        try {
            return operation(existing.accessToken)
        } catch (failure: CoreClient.Failure) {
            if (failure.status != 401) throw failure
        }
        val rotated = try {
            refresh(existing.refreshToken).also {
                require(it.refreshToken != existing.refreshToken && it.accessToken != existing.accessToken)
            }
        } catch (_: Exception) {
            // A resposta pode ter se perdido após a rotação no servidor.
            update(null)
            throw SessionExpired()
        }
        update(rotated)
        try {
            return operation(rotated.accessToken)
        } catch (failure: CoreClient.Failure) {
            if (failure.status != 401) throw failure
            update(null)
            throw SessionExpired()
        }
    }

    @Synchronized
    fun logout() {
        val existing = current ?: return
        // O cliente fica desconectado mesmo que o servidor esteja indisponível.
        update(null)
        try {
            revoke(existing.accessToken)
        } catch (failure: CoreClient.Failure) {
            if (failure.status != 401) throw failure
            val rotated = refresh(existing.refreshToken)
            require(rotated.refreshToken != existing.refreshToken && rotated.accessToken != existing.accessToken)
            revoke(rotated.accessToken)
        }
    }
}
