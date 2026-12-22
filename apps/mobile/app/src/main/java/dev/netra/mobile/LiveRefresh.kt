package dev.netra.mobile

/**
 * Política da atualização automática ("ao vivo") das telas de leitura. Funções puras, testadas na JVM.
 *
 * O app só atualiza com a tela aberta (primeiro plano); em segundo plano nada é consultado. O Core mantém as leituras dos
 * equipamentos em cache por ~20 s, então intervalos menores que isso devolveriam o mesmo dado: por isso o menor é 20 s.
 */
object LiveRefresh {
    /** Opções em segundos; 0 = desligado. */
    val OPTIONS = listOf(20, 30, 60, 0)
    const val DEFAULT = 20
    const val MAX_BACKOFF_MS = 300_000L

    fun normalize(seconds: Int): Int = if (seconds in OPTIONS) seconds else DEFAULT

    /** Próxima opção ao tocar no botão (20 → 30 → 60 → desligado → 20). */
    fun next(seconds: Int): Int = OPTIONS[(OPTIONS.indexOf(normalize(seconds)) + 1) % OPTIONS.size]

    fun label(seconds: Int): String = if (normalize(seconds) == 0) "Ao vivo: desligado" else "Ao vivo: a cada ${normalize(seconds)} s"

    /** Espera até a próxima tentativa; dobra a cada falha seguida (até 5 min) para não insistir com um Core fora do ar. */
    fun delayMs(seconds: Int, failures: Int): Long {
        val base = normalize(seconds) * 1000L
        if (base == 0L) return 0L
        return minOf(base * (1L shl failures.coerceIn(0, 4)), MAX_BACKOFF_MS)
    }

    /** Se já passou tempo suficiente desde a última leitura (usado ao voltar ao app). */
    fun due(seconds: Int, failures: Int, lastMs: Long, nowMs: Long): Boolean =
        normalize(seconds) != 0 && nowMs - lastMs >= delayMs(seconds, failures)

    fun age(ms: Long): String = when {
        ms < 5_000 -> "agora"
        ms < 60_000 -> "há ${ms / 1000} s"
        ms < 3_600_000 -> "há ${ms / 60_000} min"
        else -> "há ${ms / 3_600_000} h"
    }
}
