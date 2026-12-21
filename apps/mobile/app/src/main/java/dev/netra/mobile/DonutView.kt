package dev.netra.mobile

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.view.View

/** Rosca proporcional à contagem de cada estado; vazia quando não há dados (nunca "tudo saudável"). */
class DonutView(context: Context) : View(context) {
    class Segment(val count: Int, val color: Int)

    private var segments = emptyList<Segment>()
    private var centerValue = ""
    private var centerLabel = ""
    private val density = resources.displayMetrics.density
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val box = RectF()

    fun show(segments: List<Segment>, centerValue: String, centerLabel: String, description: String) {
        this.segments = segments.filter { it.count > 0 }
        this.centerValue = centerValue
        this.centerLabel = centerLabel
        contentDescription = description
        invalidate()
    }

    override fun onMeasure(widthSpec: Int, heightSpec: Int) {
        val size = (136 * density).toInt()
        setMeasuredDimension(resolveSize(size, widthSpec), resolveSize(size, heightSpec))
    }

    override fun onDraw(canvas: Canvas) {
        val stroke = 14 * density
        val half = minOf(width, height) / 2f - stroke
        val cx = width / 2f
        val cy = height / 2f
        box.set(cx - half, cy - half, cx + half, cy + half)
        paint.style = Paint.Style.STROKE; paint.strokeWidth = stroke; paint.strokeCap = Paint.Cap.BUTT
        paint.color = Palette.track
        canvas.drawArc(box, 0f, 360f, false, paint)
        val total = segments.sumOf { it.count }
        var start = -90f
        if (total > 0) segments.forEach {
            val sweep = 360f * it.count / total
            paint.color = it.color
            canvas.drawArc(box, start + 1.5f, (sweep - 3f).coerceAtLeast(1f), false, paint)
            start += sweep
        }
        paint.style = Paint.Style.FILL; paint.textAlign = Paint.Align.CENTER
        paint.color = Palette.text; paint.textSize = 26 * density; paint.isFakeBoldText = true
        canvas.drawText(centerValue, cx, cy + 4 * density, paint)
        paint.isFakeBoldText = false; paint.color = Palette.muted; paint.textSize = 11 * density
        canvas.drawText(centerLabel, cx, cy + 20 * density, paint)
    }
}
