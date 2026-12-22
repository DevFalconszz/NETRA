package dev.netra.mobile

import org.json.JSONArray
import org.json.JSONObject

/** Catálogo de ações como o Core o informa. O Core é a autoridade; o app só exibe e envia ids e parâmetros. */
class ActionInfo(val id: String, val integration: String, val title: String, val tier: String, val enabled: Boolean,
                 val credentialConfigured: Boolean, val verified: Boolean)

class ActionsStatus(val mode: String, val actions: List<ActionInfo>) {
    val interactive get() = mode == "interactive"
    fun usable(id: String): ActionInfo? = actions.firstOrNull { it.id == id && it.enabled && it.credentialConfigured }

    companion object {
        fun parse(json: JSONObject?): ActionsStatus? {
            json ?: return null
            val array: JSONArray = json.optJSONArray("actions") ?: JSONArray()
            return ActionsStatus(json.optString("mode", "read_only"), (0 until array.length()).mapNotNull { i ->
                array.optJSONObject(i)?.let {
                    ActionInfo(it.optString("id"), it.optString("integration"), it.optString("title"), it.optString("tier", "T2"),
                        it.optBoolean("enabled"), it.optBoolean("credential_configured"), it.optBoolean("verified"))
                }
            }.filter { it.id.isNotEmpty() })
        }
    }
}

class PreviewView(val ok: Boolean, val previewId: String?, val title: String, val tier: String, val targetLabel: String, val impact: String,
                  val reversal: String, val typed: Boolean, val unvalidated: String?, val checks: List<Pair<Boolean, String>>, val reasons: List<String>) {
    companion object {
        fun parse(json: JSONObject): PreviewView {
            fun list(key: String) = json.optJSONArray(key)
            val checks = list("checks")?.let { a -> (0 until a.length()).mapNotNull { a.optJSONObject(it)?.let { c -> c.optBoolean("ok") to c.optString("text") } } } ?: emptyList()
            val reasons = list("reasons")?.let { a -> (0 until a.length()).map { a.optString(it) } } ?: emptyList()
            return PreviewView(json.optBoolean("ok"), if (json.isNull("preview_id")) null else json.optString("preview_id"), json.optString("title"),
                json.optString("tier", "T2"), json.optString("target_label"), json.optString("impact"), json.optString("reversal"),
                json.optBoolean("requires_typed_confirmation", true), if (json.isNull("unvalidated")) null else json.optString("unvalidated"), checks, reasons)
        }
    }
}

class ExecutionView(val id: String, val actionId: String, val title: String, val target: String, val status: String, val detail: String?) {
    /** Estados finais: ações com verificação só terminam em verified/unverified/failed; as demais terminam em sent. */
    fun finished(verifiedAction: Boolean) = status == "failed" || status == "verified" || status == "unverified" || (status == "sent" && !verifiedAction)

    companion object {
        fun parse(json: JSONObject) = ExecutionView(json.optString("id"), json.optString("action_id"), json.optString("title"), json.optString("target_label"),
            json.optString("status"), if (json.isNull("detail")) null else json.optString("detail"))
    }
}

object ActionLabels {
    fun status(value: String): String = when (value) {
        "executing" -> "Executando…"
        "sent" -> "Enviado ao equipamento"
        "verified" -> "Concluído e verificado"
        "unverified" -> "Enviado, mas não foi possível confirmar o resultado"
        "failed" -> "Falhou"
        else -> "Estado desconhecido"
    }

    fun tier(value: String) = if (value == "T2") "ALTO IMPACTO" else "Efeito pequeno"

    /** Mensagem da falha de uma ação: usa o texto do Core (seguro) e cai para a genérica. */
    fun failure(error: Throwable): String = (error as? CoreClient.Failure)?.let { failure ->
        when {
            failure.status == 401 -> "Sessão expirada. Entre novamente."
            failure.serverMessage != null -> failure.serverMessage
            failure.status == 403 -> "Esta conta não pode executar ações."
            else -> null
        }
    } ?: RequestMessage.forFailure(error)
}
