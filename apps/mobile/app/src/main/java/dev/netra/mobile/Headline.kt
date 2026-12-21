package dev.netra.mobile

import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter

enum class Level { OK, WARN, DANGER, UNKNOWN }

/** Título do cartão de status. Descreve só a amostra recebida: nunca afirma "operacional" para a rede inteira. */
class Headline(val title: String, val detail: String, val level: Level) {
    companion object {
        fun from(d: Dashboard): Headline = when {
            d.sampled == 0 -> Headline("Sem dados", "Nenhum ativo na amostra.", Level.UNKNOWN)
            d.down > 0 -> Headline("Atenção: ${d.down} fora do ar", "Na amostra de ${d.sampled} ativos.", Level.DANGER)
            d.degraded > 0 -> Headline("${d.degraded} degradado${if (d.degraded > 1) "s" else ""}", "Na amostra de ${d.sampled} ativos.", Level.WARN)
            d.healthy == d.sampled -> Headline("Sem falhas na amostra", "Não comprova a saúde da rede inteira.", Level.OK)
            else -> Headline("Estado incompleto", "Há ativos com estado desconhecido.", Level.UNKNOWN)
        }
    }
}

object TimeLabel {
    private val format = DateTimeFormatter.ofPattern("dd/MM HH:mm")

    /** Data curta no fuso do aparelho; se o texto não for uma data válida, devolve vazio. */
    fun short(iso: String, zone: ZoneId = ZoneId.systemDefault()): String =
        runCatching { format.format(OffsetDateTime.parse(iso).atZoneSameInstant(zone)) }.getOrDefault("")
}
