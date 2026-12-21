package dev.netra.mobile

import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.SweepGradient
import android.provider.Settings
import android.view.MotionEvent
import android.view.View
import android.view.animation.LinearInterpolator
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

/**
 * Radar da amostra de ativos. Ângulo e anel são ilustrativos (ver [RadarLayout]); toque seleciona um ativo.
 * A varredura é decorativa e fica parada se o usuário desativou animações no Android.
 */
class RadarView(context: Context) : View(context) {
    var onSelect: ((AssetBrief) -> Unit)? = null
    private var all = emptyList<AssetBrief>()
    private var visible = emptyList<AssetBrief>()
    private var points = emptyList<RadarLayout.Point>()
    private var selectedId: String? = null
    var filter: String? = null
        set(value) { field = value; selectedId = null; refresh() }
    private var sweep = 300f
    private val density = resources.displayMetrics.density
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val animationsOn = Settings.Global.getFloat(context.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) != 0f
    private val animator = ValueAnimator.ofFloat(0f, 360f).apply {
        duration = 6000
        interpolator = LinearInterpolator()
        repeatCount = ValueAnimator.INFINITE
        addUpdateListener { sweep = it.animatedValue as Float; invalidate() }
    }

    init { importantForAccessibility = IMPORTANT_FOR_ACCESSIBILITY_YES }

    fun show(items: List<AssetBrief>) { all = items; selectedId = null; refresh() }

    private fun refresh() {
        visible = all.filter { filter == null || it.status == filter }.take(200)
        points = visible.map { RadarLayout.place(it.id, it.status) }
        val count = { status: String -> visible.count { it.status == status } }
        contentDescription = "Radar com ${visible.size} ativos: ${count("healthy")} saudáveis, ${count("degraded")} degradados, " +
            "${count("down")} fora do ar. Para navegar pelos ativos use a aba Ativos."
        invalidate()
    }

    override fun onAttachedToWindow() { super.onAttachedToWindow(); if (animationsOn && windowVisibility == VISIBLE) animator.start() }
    override fun onDetachedFromWindow() { animator.cancel(); super.onDetachedFromWindow() }
    override fun onWindowVisibilityChanged(visibility: Int) {
        super.onWindowVisibilityChanged(visibility)
        if (!animationsOn || !isAttachedToWindow) return
        if (visibility == VISIBLE) { if (!animator.isStarted) animator.start() } else animator.cancel()
    }

    private fun dp(value: Float) = value * density
    private fun radius() = min(width, height) / 2f - dp(6f)

    override fun onMeasure(widthSpec: Int, heightSpec: Int) {
        val size = resolveSize(dp(300f).toInt(), widthSpec)
        setMeasuredDimension(size, resolveSize(size, heightSpec))
    }

    override fun onDraw(canvas: Canvas) {
        val cx = width / 2f
        val cy = height / 2f
        val r = radius()
        paint.style = Paint.Style.FILL; paint.shader = null; paint.color = Palette.track
        canvas.drawCircle(cx, cy, r, paint)
        paint.style = Paint.Style.STROKE; paint.strokeWidth = dp(1f); paint.color = Palette.grid
        for (k in 1..4) canvas.drawCircle(cx, cy, r * k / 4f, paint)
        canvas.drawLine(cx - r, cy, cx + r, cy, paint); canvas.drawLine(cx, cy - r, cx, cy + r, paint)

        // Varredura: cauda translúcida atrás de uma linha de ataque.
        canvas.save()
        canvas.rotate(sweep, cx, cy)
        paint.style = Paint.Style.FILL
        paint.shader = SweepGradient(cx, cy, intArrayOf(0x0033E9A6, 0x0033E9A6, 0x6633E9A6), floatArrayOf(0f, 0.8f, 1f))
        canvas.drawCircle(cx, cy, r, paint)
        paint.shader = null; paint.style = Paint.Style.STROKE; paint.strokeWidth = dp(2f); paint.color = Palette.accent
        canvas.drawLine(cx, cy, cx + r, cy, paint)
        canvas.restore()

        paint.style = Paint.Style.FILL
        visible.forEachIndexed { i, item ->
            val p = points[i]
            val x = cx + p.x * r
            val y = cy + p.y * r
            val chosen = item.id == selectedId
            paint.color = Palette.status(item.status)
            if (chosen) {
                paint.alpha = 70; canvas.drawCircle(x, y, dp(13f), paint); paint.alpha = 255
            } else {
                paint.alpha = 60; canvas.drawCircle(x, y, dp(7f), paint); paint.alpha = 255
            }
            canvas.drawCircle(x, y, dp(if (chosen) 6f else 4f), paint)
        }
        paint.color = Palette.accent
        canvas.drawCircle(cx, cy, dp(3f), paint)
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (event.actionMasked == MotionEvent.ACTION_UP) {
            val r = radius()
            val index = RadarLayout.nearest(points, (event.x - width / 2f) / r, (event.y - height / 2f) / r, dp(24f) / r)
            if (index >= 0) { selectedId = visible[index].id; onSelect?.invoke(visible[index]); invalidate() }
            performClick()
        }
        return true
    }

    override fun performClick(): Boolean { super.performClick(); return true }
}
