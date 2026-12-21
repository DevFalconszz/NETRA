package dev.netra.mobile

import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin

/**
 * Posição de cada ativo no radar. O ângulo vem de um hash do identificador (estável entre aberturas) e
 * o anel do estado: quanto mais perto do centro, maior a atenção. NÃO representa topologia nem distância.
 */
object RadarLayout {
    data class Point(val x: Float, val y: Float)

    fun ring(status: String): Float = when (status) {
        "down" -> 0.30f
        "degraded" -> 0.54f
        "healthy" -> 0.88f
        else -> 0.72f // desconhecido ou não reconhecido
    }

    private fun hash(value: String): Int {
        var h = -2128831035
        for (c in value) { h = h xor c.code; h *= 16777619 }
        return h
    }

    fun place(id: String, status: String): Point {
        val h = hash(id)
        val angle = (h and 0xFFFF) / 65536.0 * 2 * Math.PI
        val jitter = (((h ushr 16) and 0xFF) / 255.0 - 0.5) * 0.14
        val radius = (ring(status) + jitter).coerceIn(0.12, 0.95)
        return Point((cos(angle) * radius).toFloat(), (sin(angle) * radius).toFloat())
    }

    /** Índice do ponto mais próximo dentro de [maxDistance] (em unidades do círculo unitário) ou -1. */
    fun nearest(points: List<Point>, x: Float, y: Float, maxDistance: Float): Int {
        var best = -1
        var bestDistance = maxDistance
        points.forEachIndexed { index, p ->
            val d = hypot(p.x - x, p.y - y)
            if (d <= bestDistance) { best = index; bestDistance = d }
        }
        return best
    }
}
