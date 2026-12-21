package dev.netra.mobile

import java.util.Locale

object ChartMath {
    private val pt = Locale.forLanguageTag("pt-BR")

    /** Limites do eixo vertical com folga; valores iguais ganham uma faixa mínima. */
    fun bounds(values: List<Double>): Pair<Double, Double> {
        require(values.isNotEmpty() && values.all { it.isFinite() }) { "Série inválida." }
        val low = values.min()
        val high = values.max()
        if (low == high) return (low - 1) to (high + 1)
        val pad = (high - low) * 0.08
        return (low - pad) to (high + pad)
    }

    /** Amostra mais próxima da posição horizontal [fraction] (0..1) em uma série ordenada por tempo. */
    fun nearestByTime(times: List<Long>, fraction: Float): Int {
        if (times.isEmpty()) return -1
        if (times.size == 1) return 0
        val first = times.first()
        val span = (times.last() - first).coerceAtLeast(1)
        val target = first + span * fraction.coerceIn(0f, 1f)
        var best = 0
        for (i in times.indices) if (kotlin.math.abs(times[i] - target) < kotlin.math.abs(times[best] - target)) best = i
        return best
    }

    fun format(value: Double, unit: String): String = when (unit) {
        "percent" -> String.format(pt, "%.1f %%", value)
        "milliseconds" -> String.format(pt, "%.1f ms", value)
        "seconds" -> when {
            value >= 86_400 -> String.format(pt, "%.1f d", value / 86_400)
            value >= 3_600 -> String.format(pt, "%.1f h", value / 3_600)
            else -> String.format(pt, "%.0f s", value)
        }
        "bytes" -> when {
            value >= 1_073_741_824 -> String.format(pt, "%.1f GB", value / 1_073_741_824)
            value >= 1_048_576 -> String.format(pt, "%.1f MB", value / 1_048_576)
            else -> String.format(pt, "%.0f B", value)
        }
        else -> String.format(pt, "%.1f", value)
    }
}
