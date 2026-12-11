package dev.netra.mobile

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.text.InputFilter
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject
import java.util.concurrent.Executors

/** Primeira interface experimental: sessão apenas em memória, sem escrita em equipamentos. */
class MainActivity : Activity() {
    private class Session(val client: CoreClient, tokens: SessionTokens) {
        val auth = VolatileSession(tokens, client::refresh, client::logout)
    }
    private val worker = Executors.newSingleThreadExecutor()
    private var session: Session? = null
    private var busy = false
    private var generation = 0
    private var assetOffset = 0
    private var incidentOffset = 0
    private var assetSearch = ""
    private lateinit var url: EditText
    private lateinit var username: EditText
    private lateinit var password: EditText
    private lateinit var status: TextView
    private lateinit var content: LinearLayout
    private lateinit var login: Button
    private lateinit var dashboard: Button
    private lateinit var assets: Button
    private lateinit var incidents: Button
    private lateinit var logout: Button

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        url = findViewById(R.id.coreUrl)
        username = findViewById(R.id.username)
        password = findViewById(R.id.password)
        status = findViewById(R.id.status)
        content = findViewById(R.id.content)
        login = findViewById(R.id.login)
        dashboard = findViewById(R.id.dashboard)
        assets = findViewById(R.id.assets)
        incidents = findViewById(R.id.incidents)
        logout = findViewById(R.id.logout)
        login.setOnClickListener { signIn() }
        dashboard.setOnClickListener { loadDashboard() }
        assets.setOnClickListener { loadList(false) }
        incidents.setOnClickListener { loadList(true) }
        logout.setOnClickListener { signOut() }
        status.text = "Informe um Core HTTPS confiável. A sessão fica apenas em memória."
        controls()
    }

    private fun controls() {
        val authenticated = session != null
        login.isEnabled = !busy && !authenticated
        dashboard.isEnabled = !busy && authenticated
        url.isEnabled = !busy && !authenticated
        username.isEnabled = !busy && !authenticated
        password.isEnabled = !busy && !authenticated
        assets.isEnabled = !busy && authenticated
        incidents.isEnabled = !busy && authenticated
        logout.isEnabled = !busy && authenticated
    }

    private fun signIn() {
        val client = try { CoreClient(url.text.toString()) } catch (_: Exception) {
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
            session = Session(client, tokens)
            content.removeAllViews()
            loadDashboard()
        }
    }

    private fun loadDashboard() {
        val active = session ?: return
        runRequest("Carregando visão geral…", { active.auth.read { active.client.dashboard(it) } }) { summary ->
            content.removeAllViews()
            status.text = "Visão geral · dados experimentais"
            text(if (summary.coreResponding) "Processo do Core: respondendo" else "Processo do Core: não confirmado")
            text("Ativos cadastrados: ${summary.assetTotal}")
            text("Estados dos primeiros ${summary.sampled} de ${summary.assetTotal} ativos:")
            text("Saudáveis: ${summary.healthy} · Degradados: ${summary.degraded} · Fora do ar: ${summary.down}")
            text("Desconhecidos: ${summary.unknown} · Não reconhecidos: ${summary.unrecognized}")
            text("Incidentes abertos: ${summary.openIncidents}")
            text("Severidade dos primeiros ${summary.incidentSampled} de ${summary.openIncidents} incidentes abertos:")
            text("Críticos: ${summary.critical} · Altos: ${summary.high} · Médios: ${summary.medium} · Baixos: ${summary.low} · Não reconhecidos: ${summary.unknownSeverity}")
            text("Saúde geral: desconhecida. Última coleta: indisponível.")
            text("A resposta do Core não comprova saúde da rede nem atualização recente das amostras.")
        }
    }

    private fun loadList(showIncidents: Boolean) {
        val active = session ?: return
        val offset = if (showIncidents) incidentOffset else assetOffset
        runRequest("Carregando…", {
            active.auth.read { token ->
                if (showIncidents) active.client.incidents(token, offset)
                else active.client.assets(token, offset, assetSearch)
            }
        }) { response ->
            content.removeAllViews()
            val items = response.getJSONArray("data")
            val page = PageWindow.from(response, offset)
            status.text = if (page.total == 0) "Nenhum item encontrado."
                else "Mostrando ${items.length()} itens a partir de ${page.offset} de ${page.total}."
            if (!showIncidents) {
                val search = EditText(this).apply {
                    hint = "Buscar ativo por nome"
                    setTextColor(Color.rgb(232, 244, 239))
                    setHintTextColor(Color.rgb(168, 189, 181))
                    filters = arrayOf(InputFilter.LengthFilter(120))
                    setSingleLine(true)
                    setText(assetSearch)
                }
                content.addView(search)
                content.addView(Button(this).apply {
                    text = "Buscar"
                    setOnClickListener {
                        if (busy) return@setOnClickListener
                        assetSearch = search.text.toString().trim()
                        assetOffset = 0
                        loadList(false)
                    }
                })
            }
            for (index in 0 until items.length()) {
                val item = items.getJSONObject(index)
                val id = item.getString("id")
                val title = if (showIncidents) item.optString("title") else item.optString("name")
                val label = if (showIncidents) DisplayLabels.severity(item.optString("severity"))
                    else DisplayLabels.assetStatus(item.optString("status"))
                val button = Button(this).apply {
                    text = "$title · $label"
                    isAllCaps = false
                    setOnClickListener { loadDetail(showIncidents, id) }
                }
                content.addView(button)
            }
            if (page.hasPrevious) content.addView(Button(this).apply {
                text = "Página anterior"
                setOnClickListener {
                    if (busy) return@setOnClickListener
                    if (showIncidents) incidentOffset = page.previousOffset else assetOffset = page.previousOffset
                    loadList(showIncidents)
                }
            })
            if (page.hasNext) content.addView(Button(this).apply {
                text = "Próxima página"
                setOnClickListener {
                    if (busy) return@setOnClickListener
                    if (showIncidents) incidentOffset = page.nextOffset else assetOffset = page.nextOffset
                    loadList(showIncidents)
                }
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
        }) { (detail, metrics) ->
            content.removeAllViews()
            status.text = if (showIncident) "Detalhe do incidente" else "Detalhe do ativo"
            if (showIncident) showIncidentDetail(detail) else showAssetDetail(detail, metrics)
            val back = Button(this).apply {
                text = "Voltar à lista"
                setOnClickListener { loadList(showIncident) }
            }
            content.addView(back)
        }
    }

    private fun text(value: String) {
        content.addView(TextView(this).apply {
            text = value
            textSize = 16f
            setTextColor(Color.rgb(232, 244, 239))
            setPadding(0, 8, 0, 8)
        })
    }

    private fun showAssetDetail(item: JSONObject, metrics: JSONObject?) {
        text("${item.optString("name")} · ${DisplayLabels.assetStatus(item.optString("status"))}")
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
        text("${item.optString("title")} · ${DisplayLabels.severity(item.optString("severity"))}")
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
        resetPages()
        generation++
        content.removeAllViews()
        runRequest("Encerrando sessão…", { active.auth.logout(); true },
            onFailure = { status.text = "Sessão local encerrada; o servidor não confirmou a revogação." }) {
            status.text = "Sessão encerrada."
        }
    }

    private fun resetPages() {
        assetOffset = 0
        incidentOffset = 0
        assetSearch = ""
    }

    private fun <T> runRequest(message: String, work: () -> T, onFailure: (() -> Unit)? = null, done: (T) -> Unit) {
        if (busy) return
        busy = true
        controls()
        status.text = message
        val current = generation
        worker.execute {
            val result = runCatching(work)
            runOnUiThread {
                if (current != generation || isFinishing || isDestroyed) return@runOnUiThread
                busy = false
                result.fold(onSuccess = {
                    try { done(it) } catch (_: Exception) { status.text = "Resposta do Core inválida." }
                }, onFailure = { error ->
                    if (onFailure != null) onFailure()
                    else if (error is SessionExpired || (error is CoreClient.Failure && error.status == 401)) {
                        session = null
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
