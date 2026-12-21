package dev.netra.mobile

import kotlin.math.pow

/** Razão de contraste WCAG 2.x entre duas cores sRGB opacas (#RRGGBB). */
object Contrast {
    private fun channel(value: Int): Double {
        val c = value / 255.0
        return if (c <= 0.03928) c / 12.92 else ((c + 0.055) / 1.055).pow(2.4)
    }

    private fun luminance(hex: String): Double {
        require(Regex("#[0-9A-Fa-f]{6}").matches(hex)) { "Cor inválida." }
        val rgb = hex.substring(1).chunked(2).map { it.toInt(16) }
        return 0.2126 * channel(rgb[0]) + 0.7152 * channel(rgb[1]) + 0.0722 * channel(rgb[2])
    }

    fun ratio(foreground: String, background: String): Double {
        val a = luminance(foreground)
        val b = luminance(background)
        return (maxOf(a, b) + 0.05) / (minOf(a, b) + 0.05)
    }
}
