package dev.netra.mobile

import android.content.Context
import android.graphics.Canvas
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Path
import android.graphics.Shader
import android.view.MotionEvent
import android.view.View
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

/** Gráfico de linha de uma série real. Arraste o dedo para ler cada amostra (valor e horário). */
class LineChartView(context: Context) : View(context) {
    private var series: MetricSeries? = null
    private var scrub = -1
    private val density = resources.displayMetrics.density
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val line = Path()
    private val area = Path()
    private val clock = DateTimeFormatter.ofPattern("dd/MM HH:mm").withZone(ZoneId.systemDefault())
    private var low = 0.0
    private var high = 1.0

    fun show(series: MetricSeries, name: String) {
        require(!series.isEmpty)
        this.series = series
        scrub = series.times.size - 1
        val (l, h) = ChartMath.bounds(series.values)
        low = l; high = h
        contentDescription = "Gráfico de $name: ${series.values.size} amostras, mínimo ${ChartMath.format(series.values.min(), series.unit)}, " +
            "máximo ${ChartMath.format(series.values.max(), series.unit)}, última ${ChartMath.format(series.values.last(), series.unit)}."
        rebuild(); invalidate()
    }

    private fun dp(v: Float) = v * density
    private fun left() = dp(8f)
    private fun right() = width - dp(8f)
    private fun top() = dp(34f)
    private fun bottom() = height - dp(24f)
    private fun xOf(time: Long, s: MetricSeries): Float {
        val span = (s.times.last() - s.times.first()).coerceAtLeast(1)
        return if (s.times.size == 1) (left() + right()) / 2 else left() + (right() - left()) * (time - s.times.first()) / span
    }
    private fun yOf(value: Double) = (bottom() - (bottom() - top()) * ((value - low) / (high - low))).toFloat()

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) { rebuild() }

    private fun rebuild() {
        val s = series ?: return
        if (width == 0) return
        line.reset(); area.reset()
        s.times.indices.forEach { i ->
            val x = xOf(s.times[i], s); val y = yOf(s.values[i])
            if (i == 0) { line.moveTo(x, y); area.moveTo(x, bottom()); area.lineTo(x, y) } else { line.lineTo(x, y); area.lineTo(x, y) }
        }
        area.lineTo(xOf(s.times.last(), s), bottom()); area.close()
    }

    override fun onMeasure(widthSpec: Int, heightSpec: Int) =
        setMeasuredDimension(resolveSize((300 * density).toInt(), widthSpec), resolveSize((210 * density).toInt(), heightSpec))

    override fun onDraw(canvas: Canvas) {
        val s = series ?: return
        paint.style = Paint.Style.STROKE; paint.strokeWidth = dp(1f); paint.color = Palette.grid
        for (k in 0..3) { val y = top() + (bottom() - top()) * k / 3f; canvas.drawLine(left(), y, right(), y, paint) }
        paint.style = Paint.Style.FILL; paint.textSize = dp(10f); paint.color = Palette.muted; paint.textAlign = Paint.Align.LEFT
        canvas.drawText(clock.format(Instant.ofEpochMilli(s.times.first())), left(), height - dp(6f), paint)
        paint.textAlign = Paint.Align.RIGHT
        canvas.drawText(clock.format(Instant.ofEpochMilli(s.times.last())), right(), height - dp(6f), paint)

        paint.shader = LinearGradient(0f, top(), 0f, bottom(), 0x5533E9A6, 0x0033E9A6, Shader.TileMode.CLAMP)
        canvas.drawPath(area, paint); paint.shader = null
        paint.style = Paint.Style.STROKE; paint.strokeWidth = dp(2.5f); paint.color = Palette.accent
        paint.strokeJoin = Paint.Join.ROUND; paint.strokeCap = Paint.Cap.ROUND
        if (s.times.size > 1) canvas.drawPath(line, paint)

        if (scrub in s.times.indices) {
            val x = xOf(s.times[scrub], s); val y = yOf(s.values[scrub])
            paint.strokeWidth = dp(1f); paint.color = Palette.muted; canvas.drawLine(x, top(), x, bottom(), paint)
            paint.style = Paint.Style.FILL; paint.color = Palette.accent; canvas.drawCircle(x, y, dp(5f), paint)
            paint.color = Palette.text; paint.textSize = dp(13f); paint.textAlign = Paint.Align.LEFT; paint.isFakeBoldText = true
            canvas.drawText("${ChartMath.format(s.values[scrub], s.unit)} · ${clock.format(Instant.ofEpochMilli(s.times[scrub]))}", left(), dp(20f), paint)
            paint.isFakeBoldText = false
        }
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        val s = series ?: return false
        if (event.actionMasked == MotionEvent.ACTION_DOWN) parent?.requestDisallowInterceptTouchEvent(true)
        if (event.actionMasked == MotionEvent.ACTION_UP || event.actionMasked == MotionEvent.ACTION_CANCEL) {
            parent?.requestDisallowInterceptTouchEvent(false)
        } else {
            scrub = ChartMath.nearestByTime(s.times, ((event.x - left()) / (right() - left())))
            invalidate()
        }
        if (event.actionMasked == MotionEvent.ACTION_UP) performClick()
        return true
    }

    override fun performClick(): Boolean { super.performClick(); return true }
}
