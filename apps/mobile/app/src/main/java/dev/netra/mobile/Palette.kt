package dev.netra.mobile

import android.graphics.Color

object Palette {
    val accent = Color.parseColor("#33E9A6")
    val text = Color.parseColor("#EFFAF4")
    val muted = Color.parseColor("#B5CFC1")
    val warn = Color.parseColor("#FFD166")
    val danger = Color.parseColor("#FF6B86")
    val unknown = Color.parseColor("#8FAAA0")
    val grid = Color.parseColor("#1A5A44")
    val track = Color.parseColor("#12261F")

    fun status(value: String): Int = when (value) {
        "healthy" -> accent
        "degraded" -> warn
        "down" -> danger
        else -> unknown
    }

    fun severity(value: String): Int = when (value) {
        "critical", "high" -> danger
        "medium" -> warn
        "low" -> accent
        else -> unknown
    }
}
