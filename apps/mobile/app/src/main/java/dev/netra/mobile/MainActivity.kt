package dev.netra.mobile

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.text.InputFilter
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import org.json.JSONObject
import java.util.concurrent.Executors

/** Interface experimental, sem escrita em equipamentos. */
class MainActivity : Activity() {
    private class Session(val client: CoreClient, tokens: SessionTokens, store: VaultSessionStore?, pin: SpkiPin?) {
        // Cada troca de tokens é persistida cifrada (com a identidade confirmada); perda da sessão apaga tudo.
        val auth = VolatileSession(tokens, client::refresh, client::logout) { current ->
            if (current == null) store?.clear() else runCatching { store?.save(client.baseUrl, current, pin) }.onFailure { store?.clear() }
        }
    }
    /** Identidade confirmada pelo operador para o endereço digitado; vale só para ele. */
    private var confirmedPin: Pair<String, SpkiPin>? = null
    private var store: VaultSessionStore? = null
    private val cache = ResponseCache()
    private val worker = Executors.newSingleThreadExecutor()
    private var session: Session? = null
    private var busy = false
    private var generation = 0
    private var assetSelection = ListSelection()
    private var incidentSelection = ListSelection()
    private lateinit var url: EditText
    private lateinit var username: EditText
    private lateinit var password: EditText
    private lateinit var status: TextView
    private lateinit var content: LinearLayout
    private lateinit var login: Button
    private lateinit var verify: Button
    private lateinit var dashboard: Button
    private lateinit var assets: Button
    private lateinit var incidents: Button
    private lateinit var logout: Button
    private lateinit var loginPanel: View
    private lateinit var navigationPanel: View

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        url = findViewById(R.id.coreUrl)
        username = findViewById(R.id.username)
        password = findViewById(R.id.password)
        status = findViewById(R.id.status)
        content = findViewById(R.id.content)
        login = findViewById(R.id.login)
        verify = findViewById(R.id.verify)
        dashboard = findViewById(R.id.dashboard)
        assets = findViewById(R.id.assets)
        incidents = findViewById(R.id.incidents)
        logout = findViewById(R.id.logout)
        loginPanel = findViewById(R.id.loginPanel)
        navigationPanel = findViewById(R.id.navigationPanel)
        login.setOnClickListener { signIn() }
        verify.setOnClickListener { verifyIdentity() }
        dashboard.setOnClickListener { loadDashboard() }
        assets.setOnClickListener { loadList(false) }
        incidents.setOnClickListener { loadList(true) }
        logout.setOnClickListener { signOut() }
        status.text = "Informe um Core HTTPS confiável."
        store = runCatching { KeystoreVault.store(this) }.getOrNull()
        restoreSession()
        controls()
    }

    private fun controls() {
        val authenticated = session != null
        loginPanel.visibility = if (authenticated) View.GONE else View.VISIBLE
        navigationPanel.visibility = if (authenticated) View.VISIBLE else View.GONE
        login.isEnabled = !busy && !authenticated
        verify.isEnabled = !busy && !authenticated
        dashboard.isEnabled = !busy && authenticated
        url.isEnabled = !busy && !authenticated
        username.isEnabled = !busy && !authenticated
        password.isEnabled = !busy && !authenticated
        assets.isEnabled = !busy && authenticated
        incidents.isEnabled = !busy && authenticated
        logout.isEnabled = !busy && authenticated
    }

    /** Retoma a sessão cifrada, se houver. Se o servidor recusar, o fluxo de refresh decide. */
    private fun restoreSession() {
        val saved = store?.load() ?: return
        val client = runCatching { CoreClient(saved.url, saved.pin) }.getOrNull() ?: run { store?.clear(); return }
        url.setText(saved.url)
        session = Session(client, saved.tokens, store, saved.pin)
        loadDashboard()
    }

    /** Lê a impressão digital só pelo handshake e pede ao operador que a compare com a do computador do Core. */
    private fun verifyIdentity() {
        val address = try { CoreUrl.validate(url.text.toString()) } catch (_: Exception) {
            status.text = "Endereço inválido. Use HTTPS e termine em /api/v1."
            return
        }
        runRequest("Lendo a identidade do Core…", { FingerprintProbe.fetch(address) }) { found ->
            confirmedPin = null
            content.removeAllViews()
            status.text = "Compare com o computador do Core"
            text("Impressão digital (SHA-256) apresentada por $address:")
            text(found.display().split(":").chunked(8).joinToString("\n") { it.joinToString(":") })
            text("No computador do Core, execute  python -m app.tls_setup --dir <pasta> --show  e confira se o valor é exatamente o mesmo. Se diferir, não confirme: pode ser outro servidor.")
            content.addView(secondaryButton("Confirmo: é igual à do meu Core") {
                confirmedPin = address to found
                content.removeAllViews()
                status.text = "Identidade confirmada. Informe usuário e senha e toque em Entrar."
            })
            content.addView(secondaryButton("Cancelar") { content.removeAllViews(); status.text = "Verificação cancelada." })
        }
    }

    private fun signIn() {
        val typed = url.text.toString()
        val pin = confirmedPin?.takeIf { it.first == runCatching { CoreUrl.validate(typed) }.getOrNull() }?.second
        val client = try { CoreClient(typed, pin) } catch (_: Exception) {
            status.text = "Endereço inválido. Use HTTPS e termine em /api/v1."
            return
        }
        val user = username.text.toString()
        val secret = password.text.toString()
        password.text.clear()
        if (user.isBlank() || secret.isEmpty()) {
            status.text = "Informe usuário e senha."
            return
        }
        runRequest("Autenticando…", { client.login(user, secret) }) { tokens ->
            resetPages()
            session = Session(client, tokens, store, pin)
            store?.let { runCatching { it.save(client.baseUrl, tokens, pin) } }
            content.removeAllViews()
            loadDashboard()
        }
    }

    private fun loadDashboard() {
        val active = session ?: return
        runRequest("Carregando visão geral…", { active.auth.read { active.client.dashboard(it) } }, cacheKey = "dashboard") { summary ->
            content.removeAllViews()
            selectNavigation(dashboard)
            status.text = "Visão geral · dados experimentais"
            card("CENTRO DE OPERAÇÕES", "Sua infraestrutura em perspectiva", "Leitura experimental · sem comandos em equipamentos")
            card("CORE", if (summary.coreResponding) "Processo respondendo" else "Resposta não confirmada",
                "A resposta do Core não comprova a saúde da rede.")
            metricShortcuts(summary)
            sectionTitle("Resumo da observação")
            chart(SampleChart.assets(summary))
            chart(SampleChart.incidents(summary))
            card("CONTEXTO", "Saúde geral desconhecida", "Última coleta indisponível. As amostras podem estar desatualizadas.")
        }
    }

    private fun loadList(showIncidents: Boolean, selection: ListSelection =
        if (showIncidents) incidentSelection else assetSelection) {
        val active = session ?: return
        val offset = selection.offset
        runRequest("Carregando…", {
            active.auth.read { token ->
                if (showIncidents) active.client.incidents(token, offset)
                else active.client.assets(token, offset, selection.query)
            }
        }, cacheKey = "list:$showIncidents:$offset:${selection.query}") { response ->
            val items = response.getJSONArray("data")
            val page = PageWindow.from(response, offset)
            val rows = (0 until items.length()).map { index ->
                val item = items.getJSONObject(index)
                val id = java.util.UUID.fromString(item.getString("id")).toString()
                val title = if (showIncidents) item.getString("title") else item.getString("name")
                val label = if (showIncidents) DisplayLabels.severity(item.optString("severity"))
                    else DisplayLabels.assetStatus(item.optString("status"))
                Triple(id, title, label)
            }
            if (showIncidents) incidentSelection = selection else assetSelection = selection
            content.removeAllViews()
            selectNavigation(if (showIncidents) incidents else assets)
            status.text = if (page.total == 0) "Nenhum item encontrado."
                else "Mostrando ${items.length()} itens a partir de ${page.offset} de ${page.total}."
            sectionTitle(if (showIncidents) "Incidentes" else "Ativos")
            if (!showIncidents) {
                val search = EditText(this).apply {
                    hint = "Buscar ativo por nome"
                    contentDescription = "Buscar ativo por nome"
                    setTextColor(Color.rgb(232, 244, 239))
                    setHintTextColor(Color.rgb(168, 189, 181))
                    filters = arrayOf(InputFilter.LengthFilter(120))
                    setSingleLine(true)
                    setBackgroundResource(R.drawable.netra_field)
                    setPadding(dp(16), 0, dp(16), 0)
                    minHeight = dp(56)
                    setText(selection.query)
                }
                content.addView(search)
                content.addView(secondaryButton("Buscar") {
                        if (!busy) loadList(false, selection.search(search.text.toString()))
                })
            }
            for ((id, title, label) in rows) {
                val button = secondaryButton("$title\n$label  ›") { loadDetail(showIncidents, id) }
                content.addView(button)
            }
            if (rows.isEmpty()) text("Não há itens para esta seleção.")
            if (page.hasPrevious) content.addView(secondaryButton("Página anterior") {
                    if (!busy) loadList(showIncidents, selection.page(page.previousOffset))
            })
            if (page.hasNext) content.addView(secondaryButton("Próxima página") {
                    if (!busy) loadList(showIncidents, selection.page(page.nextOffset))
            })
        }
    }

    private fun loadDetail(showIncident: Boolean, id: String) {
        val active = session ?: return
        runRequest("Carregando detalhe…", {
            active.auth.read { token ->
                if (showIncident) {
                    active.client.incident(token, id) to null
                } else {
                    active.client.asset(token, id) to active.client.latestMetrics(token, id)
                }
            }
        }, cacheKey = "detail:$showIncident:$id") { (detail, metrics) ->
            content.removeAllViews()
            status.text = if (showIncident) "Detalhe do incidente" else "Detalhe do ativo"
            if (showIncident) showIncidentDetail(detail) else showAssetDetail(detail, metrics)
            val back = secondaryButton("Voltar à lista") { loadList(showIncident) }
            content.addView(back)
        }
    }

    private fun text(value: String, title: Boolean = false) {
        content.addView(TextView(this).apply {
            if (title) heading(this)
            text = value
            textSize = 16f
            setTextColor(Color.rgb(232, 244, 239))
            setPadding(0, 8, 0, 8)
        })
    }

    /** Permite navegar por títulos no TalkBack (API 28+); em versões anteriores não tem efeito. */
    private fun heading(view: View) {
        if (android.os.Build.VERSION.SDK_INT >= 28) view.isAccessibilityHeading = true
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density + 0.5f).toInt()

    private fun selectNavigation(selected: Button) {
        listOf(dashboard, assets, incidents).forEach { button ->
            button.isSelected = button === selected
        }
    }

    private fun sectionTitle(value: String) {
        content.addView(TextView(this).apply {
            text = value
            textSize = 19f
            setTextColor(Color.rgb(239, 250, 244))
            setTypeface(null, android.graphics.Typeface.BOLD)
            setPadding(0, dp(12), 0, dp(12))
            heading(this)
        })
    }

    private fun metricShortcuts(summary: Dashboard) {
        sectionTitle("Acessos rápidos")
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        fun shortcut(value: String, label: String, action: View.OnClickListener): Button = Button(this).apply {
            text = "$value\n$label  ›"
            contentDescription = "$label: $value. Abrir lista de $label."
            isAllCaps = false
            textSize = 15f
            setTextColor(Color.rgb(239, 250, 244))
            setBackgroundResource(R.drawable.netra_secondary)
            minHeight = dp(84)
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply { marginEnd = dp(6); marginStart = dp(6) }
            setOnClickListener(action)
        }
        row.addView(shortcut(summary.assetTotal.toString(), "Ativos") { loadList(false) })
        row.addView(shortcut(summary.openIncidents.toString(), "Incidentes") { loadList(true) })
        content.addView(row)
    }

    /** As barras usam exclusivamente a contagem da amostra; rótulos expõem os valores ao TalkBack. */
    private fun chart(data: SampleChart) {
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundResource(R.drawable.netra_panel)
            setPadding(dp(18), dp(18), dp(18), dp(18))
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(12) }
        }
        fun label(value: String, size: Float, color: Int) = TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
        }
        panel.addView(label(data.title, 18f, Color.rgb(239, 250, 244)).also { heading(it) })
        panel.addView(label("Amostra: ${data.sampleSize} de ${data.total} · não é histórico", 13f,
            Color.rgb(181, 207, 193)).apply { setPadding(0, dp(6), 0, dp(12)) })
        if (data.sampleSize == 0) {
            panel.addView(label("Sem dados na amostra.", 14f, Color.rgb(181, 207, 193)))
        } else {
            data.rows.forEach { row ->
                panel.addView(label("${row.label}: ${row.count} de ${data.sampleSize}", 14f,
                    Color.rgb(232, 244, 239)).apply { setPadding(0, dp(8), 0, dp(4)) })
                panel.addView(ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
                    max = data.sampleSize
                    progress = row.count
                    progressTintList = android.content.res.ColorStateList.valueOf(Color.rgb(51, 233, 166))
                    progressBackgroundTintList = android.content.res.ColorStateList.valueOf(Color.rgb(28, 58, 47))
                    importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO
                    layoutParams = LinearLayout.LayoutParams(-1, dp(8))
                })
            }
        }
        content.addView(panel)
    }

    private fun secondaryButton(label: String, action: View.OnClickListener): Button = Button(this).apply {
        text = label
        isAllCaps = false
        setTextColor(Color.rgb(239, 250, 244))
        setBackgroundResource(R.drawable.netra_secondary)
        minHeight = dp(52)
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(10) }
        setOnClickListener(action)
    }

    private fun card(title: String, value: String, detail: String) {
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundResource(R.drawable.netra_panel)
            setPadding(dp(18), dp(18), dp(18), dp(18))
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(12) }
        }
        fun line(value: String, size: Float, color: Int) = TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            setPadding(0, 0, 0, dp(8))
        }
        panel.addView(line(title, 11f, Color.rgb(99, 224, 163)))
        panel.addView(line(value, 20f, Color.rgb(239, 250, 244)).also { heading(it) })
        panel.addView(line(detail, 14f, Color.rgb(181, 207, 193)))
        content.addView(panel)
    }

    private fun showAssetDetail(item: JSONObject, metrics: JSONObject?) {
        text("${item.optString("name")} · ${DisplayLabels.assetStatus(item.optString("status"))}", title = true)
        text("Tipo: ${item.optString("type")} · Origem: ${item.optString("source")}")
        text("Última observação: ${if (item.isNull("last_seen_at")) "sem informação" else item.optString("last_seen_at")}")
        val interfaces = item.optJSONArray("interfaces")
        text(if (interfaces == null) "Interfaces: sem informação" else "Interfaces: ${interfaces.length()}")
        if (interfaces != null) for (i in 0 until interfaces.length()) {
            val port = interfaces.getJSONObject(i)
            text("  ${port.optString("name")} · ${port.optString("status")}")
        }
        val services = item.optJSONArray("services")
        text(if (services == null) "Serviços: sem informação" else "Serviços: ${services.length()}")
        if (services != null) for (i in 0 until services.length()) {
            val service = services.getJSONObject(i)
            text("  ${service.optString("name")} · ${service.optString("state")}")
        }
        val values = metrics?.optJSONObject("metrics")
        if (values == null || values.length() == 0) text("Sem métricas disponíveis.")
        else {
            text("Métricas (horários sintéticos podem estar desatualizados):")
            metrics?.let { if (!it.isNull("captured_at")) text("  Captura: ${it.optString("captured_at")}") }
            val keys = values.keys()
            while (keys.hasNext()) {
                val name = keys.next()
                val value = values.getJSONObject(name)
                text("  $name: ${value.optString("value")} ${value.optString("unit")}")
            }
        }
    }

    private fun showIncidentDetail(item: JSONObject) {
        text("${item.optString("title")} · ${DisplayLabels.severity(item.optString("severity"))}", title = true)
        text("Estado: ${DisplayLabels.incidentStatus(item.optString("status"))} · Abertura: ${item.optString("opened_at")}")
        val events = item.optJSONArray("events")
        if (events == null || events.length() == 0) text("Sem eventos disponíveis.")
        else for (i in 0 until events.length()) {
            val event = events.getJSONObject(i)
            text("${event.optString("created_at")} · ${event.optString("type")}\n${event.optString("message")}")
        }
    }

    private fun signOut() {
        val active = session ?: return
        session = null
        store?.clear()
        cache.clear()
        resetPages()
        generation++
        content.removeAllViews()
        runRequest("Encerrando sessão…", { active.auth.logout(); true },
            onFailure = { status.text = "Sessão local encerrada; o servidor não confirmou a revogação." }) {
            status.text = "Sessão encerrada."
        }
    }

    private fun resetPages() {
        assetSelection = ListSelection()
        incidentSelection = ListSelection()
    }

    /**
     * [cacheKey] liga a tela à última leitura boa: em sucesso ela é guardada (memória); sem rede,
     * é reexibida com aviso. Falhas de identidade, autenticação ou resposta nunca usam o cache.
     */
    @Suppress("UNCHECKED_CAST")
    private fun <T : Any> runRequest(message: String, work: () -> T, onFailure: (() -> Unit)? = null,
                                     cacheKey: String? = null, done: (T) -> Unit) {
        if (busy) return
        busy = true
        controls()
        status.text = message
        val current = generation
        worker.execute {
            val result = runCatching(work)
            result.getOrNull()?.let { if (cacheKey != null) cache.put(cacheKey, it, System.currentTimeMillis()) }
            val stale = if (result.isFailure && cacheKey != null && ResponseCache.mayServeStale(result.exceptionOrNull()!!))
                cache.get(cacheKey, System.currentTimeMillis()) else null
            runOnUiThread {
                if (current != generation || isFinishing || isDestroyed) return@runOnUiThread
                busy = false
                if (stale != null) {
                    try {
                        done(stale.value as T)
                        val time = java.text.DateFormat.getTimeInstance(java.text.DateFormat.SHORT).format(java.util.Date(stale.savedAt))
                        status.text = "Sem conexão · dados de $time, podem estar desatualizados.\n${status.text}"
                    } catch (_: Exception) { status.text = "Resposta do Core inválida." }
                    controls()
                    return@runOnUiThread
                }
                result.fold(onSuccess = {
                    try { done(it) } catch (_: Exception) { status.text = "Resposta do Core inválida." }
                }, onFailure = { error ->
                    if (onFailure != null) onFailure()
                    else if (error is SessionExpired || (error is CoreClient.Failure && error.status == 401)) {
                        session = null
                        cache.clear()
                        resetPages()
                        content.removeAllViews()
                        status.text = "Autenticação inválida ou expirada. Entre novamente."
                    } else {
                        content.removeAllViews()
                        status.text = RequestMessage.forFailure(error)
                    }
                })
                controls()
            }
        }
    }

    override fun onDestroy() {
        generation++
        session = null
        password.text.clear()
        worker.shutdownNow()
        super.onDestroy()
    }
}
