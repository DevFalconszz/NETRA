package dev.netra.mobile

/** Valores desconhecidos não são apresentados como saudáveis. */
object DisplayLabels {
    fun assetStatus(value: String): String = when (value) {
        "healthy" -> "Saudável"
        "degraded" -> "Degradado"
        "down" -> "Fora do ar"
        "unknown" -> "Desconhecido"
        else -> "Não reconhecido"
    }

    fun severity(value: String): String = when (value) {
        "critical" -> "Crítica"
        "high" -> "Alta"
        "medium" -> "Média"
        "low" -> "Baixa"
        else -> "Não reconhecida"
    }

    fun incidentStatus(value: String): String = when (value) {
        "open" -> "Aberto"
        "acknowledged" -> "Reconhecido"
        "resolved" -> "Resolvido"
        else -> "Não reconhecido"
    }

    fun metric(value: String): String = when (value) {
        "cpu" -> "CPU"
        "memory" -> "Memória"
        "latency" -> "Latência"
        "packet_loss" -> "Perda de pacotes"
        "uptime" -> "Tempo ativo"
        else -> value
    }
}
