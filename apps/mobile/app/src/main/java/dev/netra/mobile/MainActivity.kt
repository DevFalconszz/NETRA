package dev.netra.mobile

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.graphics.Typeface
import android.text.InputFilter
import android.text.SpannableString
import android.text.Spanned
import android.text.style.ForegroundColorSpan
import android.view.Gravity
import android.widget.HorizontalScrollView
import android.widget.ScrollView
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
    private var profiles: VaultProfileStore? = null
    private var hasProfile = false
    private val cache = ResponseCache()
    private val worker = Executors.newSingleThreadExecutor()
    private var session: Session? = null
    private var busy = false
    private var generation = 0
    private enum class Live { NONE, DASHBOARD, NETWORK }
    private var liveScreen = Live.NONE
    private var liveSeconds = LiveRefresh.DEFAULT
    private var liveFailures = 0
    private var liveLast = 0L
    private var liveHold = false          // resultado de uma ação na tela: não reconstruir até o operador navegar
    private var openDialogs = 0
    private var inForeground = false
    private var quietRefresh = false
    private val liveHandler = android.os.Handler(android.os.Looper.getMainLooper())
    private val liveTick = Runnable { liveRun() }
    private lateinit var liveToggle: Button
    private lateinit var scroll: ScrollView
    private val livePrefs get() = getSharedPreferences("netra_live", MODE_PRIVATE)
    private var assetSelection = ListSelection()
    private var incidentSelection = ListSelection()
    private lateinit var url: EditText
    private lateinit var username: EditText
    private lateinit var password: EditText
    private lateinit var status: TextView
    private lateinit var content: LinearLayout
    private lateinit var login: Button
    private lateinit var verify: Button
    private lateinit var forget: Button
    private lateinit var dashboard: Button
    private lateinit var assets: Button
    private lateinit var network: Button
    private lateinit var incidents: Button
    private lateinit var logout: Button
    private lateinit var loginPanel: View
    private lateinit var updateBanner: Button
    private lateinit var updateAuto: android.widget.Switch
    private lateinit var checkUpdate: Button
    private lateinit var bell: View
    private lateinit var bellDot: View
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
        forget = findViewById(R.id.forget)
        dashboard = findViewById(R.id.dashboard)
        assets = findViewById(R.id.assets)
        network = findViewById(R.id.network)
        incidents = findViewById(R.id.incidents)
        logout = findViewById(R.id.logout)
        loginPanel = findViewById(R.id.loginPanel)
        bell = findViewById(R.id.bell)
        updateBanner = findViewById(R.id.updateBanner)
        updateAuto = findViewById(R.id.updateAuto)
        scroll = findViewById(R.id.scroll)
        liveToggle = findViewById(R.id.liveToggle)
        liveSeconds = LiveRefresh.normalize(livePrefs.getInt("seconds", LiveRefresh.DEFAULT))
        liveToggle.text = LiveRefresh.label(liveSeconds)
        liveToggle.setOnClickListener {
            liveSeconds = LiveRefresh.next(liveSeconds)
            livePrefs.edit().putInt("seconds", liveSeconds).apply()
            liveToggle.text = LiveRefresh.label(liveSeconds)
            liveFailures = 0
            if (liveScreen != Live.NONE) stampLive()
            liveSchedule()
        }
        checkUpdate = findViewById(R.id.checkUpdate)
        findViewById<TextView>(R.id.versionLabel).text = "EXPERIMENTAL · v${installedVersion()}"
        updateAuto.isChecked = updatePrefs.getBoolean("enabled", true)
        updateAuto.setOnCheckedChangeListener { _, on -> updatePrefs.edit().putBoolean("enabled", on).apply(); if (on) checkForUpdate(false) }
        checkUpdate.setOnClickListener { checkForUpdate(true) }
        updateBanner.setOnClickListener { availableUpdate?.let { showUpdateDialog(it) } }
        bellDot = findViewById(R.id.bellDot)
        bell.setOnClickListener { if (!busy) loadList(true) }
        navigationPanel = findViewById(R.id.navigationPanel)
        login.setOnClickListener { signIn() }
        verify.setOnClickListener { verifyIdentity() }
        forget.setOnClickListener { forgetProfile() }
        dashboard.setOnClickListener { loadDashboard() }
        assets.setOnClickListener { loadList(false) }
        network.setOnClickListener { loadNetwork() }
        incidents.setOnClickListener { loadList(true) }
        logout.setOnClickListener { signOut() }
        status.text = "Informe um Core HTTPS confiável."
        store = runCatching { KeystoreVault.store(this) }.getOrNull()
        profiles = runCatching { KeystoreVault.profileStore(this) }.getOrNull()
        restoreSession()
        if (session == null) restoreProfile()
        controls()
        showUpdateBanner(storedRelease())     // resultado anterior: aparece mesmo sem internet
        checkForUpdate(false)                  // e revalida em segundo plano (a cada 6 h, se permitido)
    }

    /** Sem sessão salva: reaproveita o Core já conhecido (endereço e identidade confirmada), nunca credenciais. */
    private fun restoreProfile() {
        val saved = profiles?.load() ?: return
        hasProfile = true
        url.setText(saved.url)
        confirmedPin = saved.pin?.let { saved.url to it }
        status.text = if (saved.pin != null) "Core salvo carregado. A identidade já foi confirmada; informe usuário e senha."
            else "Core salvo carregado. Verifique a identidade antes de entrar."
    }

    private fun rememberProfile(address: String, pin: SpkiPin?) {
        profiles?.let { hasProfile = runCatching { it.save(CoreProfile(address, pin)) }.isSuccess }
    }

    private fun forgetProfile() {
        profiles?.clear()
        hasProfile = false
        confirmedPin = null
        url.setText("")
        content.removeAllViews()
        status.text = "Core salvo esquecido. Informe um Core HTTPS confiável."
        controls()
    }

    private fun controls() {
        val authenticated = session != null
        loginPanel.visibility = if (authenticated) View.GONE else View.VISIBLE
        navigationPanel.visibility = if (authenticated) View.VISIBLE else View.GONE
        bell.visibility = if (authenticated) View.VISIBLE else View.INVISIBLE
        if (!authenticated) bellDot.visibility = View.GONE
        login.isEnabled = !busy && !authenticated
        verify.isEnabled = !busy && !authenticated
        forget.visibility = if (!authenticated && hasProfile) View.VISIBLE else View.GONE
        forget.isEnabled = !busy && !authenticated
        dashboard.isEnabled = !busy && authenticated
        url.isEnabled = !busy && !authenticated
        username.isEnabled = !busy && !authenticated
        password.isEnabled = !busy && !authenticated
        assets.isEnabled = !busy && authenticated
        network.isEnabled = !busy && authenticated
        incidents.isEnabled = !busy && authenticated
        logout.isEnabled = !busy && authenticated
        liveToggle.visibility = if (authenticated) View.VISIBLE else View.GONE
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
                rememberProfile(address, found)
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
            rememberProfile(client.baseUrl, pin)
            content.removeAllViews()
            loadDashboard()
        }
    }

    // ---------- Atualização do aplicativo (GitHub oficial) ----------

    private val updates = Executors.newSingleThreadExecutor()
    private var availableUpdate: AppRelease? = null
    private var installReceiver: android.content.BroadcastReceiver? = null
    private var downloading = false
    private val updatePrefs get() = getSharedPreferences("netra_update", MODE_PRIVATE)

    private fun installedVersion(): String =
        runCatching { packageManager.getPackageInfo(packageName, 0).versionName }.getOrNull().orEmpty().ifBlank { "desconhecida" }

    private fun saveRelease(release: AppRelease?) {
        val json = release?.let {
            JSONObject().put("version", it.version).put("tag", it.tag).put("notes", it.notes).put("page", it.pageUrl)
                .put("apkName", it.apkName).put("apkUrl", it.apkUrl).put("apkSize", it.apkSize).put("sums", it.sumsUrl).toString()
        }
        updatePrefs.edit().putString("latest", json).putLong("lastCheck", System.currentTimeMillis()).apply()
    }

    /** Lê o último resultado guardado; revalida a política (só versão mais nova, só URLs do GitHub oficial). */
    private fun storedRelease(): AppRelease? = runCatching {
        val json = JSONObject(updatePrefs.getString("latest", null) ?: return null)
        val tag = json.getString("tag")
        val prefix = "https://github.com/${UpdatePolicy.REPO}/releases/download/$tag/"
        AppRelease(json.getString("version"), tag, json.optString("notes"), json.optString("page"), json.getString("apkName"),
            json.getString("apkUrl"), json.getLong("apkSize"), json.getString("sums"))
            .takeIf { Versions.isNewer(it.tag, installedVersion()) && it.apkUrl.startsWith(prefix) && it.sumsUrl.startsWith(prefix) &&
                UpdatePolicy.allowedUrl(it.apkUrl) && UpdatePolicy.allowedUrl(it.sumsUrl) }
    }.getOrNull()

    private fun showUpdateBanner(release: AppRelease?) {
        availableUpdate = release
        updateBanner.visibility = if (release != null && updatePrefs.getString("dismissed", null) != release.tag) View.VISIBLE else View.GONE
        if (release != null) {
            updateBanner.text = "Atualização disponível: ${release.version}  ›"
            updateBanner.contentDescription = "Atualização disponível, versão ${release.version}. Toque para ver e instalar."
        }
    }

    /** Procura no GitHub (em segundo plano). [manual] mostra o resultado mesmo sem novidade ou sem internet. */
    private fun checkForUpdate(manual: Boolean) {
        if (!manual && (!updatePrefs.getBoolean("enabled", true) ||
                System.currentTimeMillis() - updatePrefs.getLong("lastCheck", 0) < UpdatePolicy.CHECK_INTERVAL_MS)) return
        if (manual) status.text = "Procurando atualização…"
        updates.execute {
            val result = runCatching { UpdateChecker(GithubHttp::get).latest(installedVersion()) }
            runOnUiThread {
                if (isFinishing || isDestroyed) return@runOnUiThread
                result.onSuccess { release ->
                    saveRelease(release)
                    if (manual) updatePrefs.edit().remove("dismissed").apply()
                    showUpdateBanner(release)
                    if (manual) {
                        if (release == null) status.text = "O NETRA ${installedVersion()} é a versão mais recente."
                        else { status.text = "Atualização disponível: ${release.version}"; showUpdateDialog(release) }
                    }
                }.onFailure { error -> if (manual) status.text = (error as? UpdateException)?.message ?: "Não foi possível procurar atualização agora." }
            }
        }
    }

    private fun showUpdateDialog(release: AppRelease) {
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(8), dp(20), dp(4)) }
        box.addView(label("Instalada: ${installedVersion()}  →  Nova: ${release.version}", 15f, Palette.text, true))
        if (release.notes.isNotBlank()) box.addView(label(release.notes.take(700), 13f, Palette.muted).apply { setPadding(0, dp(10), 0, 0) })
        box.addView(label("O pacote é baixado do GitHub oficial do NETRA e conferido por SHA-256 antes de instalar. O Android vai pedir sua confirmação. " +
            "Os pacotes ainda não têm assinatura digital própria: só instale se confiar na origem.", 12f, Palette.warn).apply { setPadding(0, dp(10), 0, 0) })
        val dialog = android.app.AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle("Atualização disponível").setView(ScrollView(this).apply { addView(box) })
            .setPositiveButton("Baixar e instalar") { _, _ -> startUpdate(release) }
            .setNeutralButton("Ver no GitHub") { _, _ ->
                if (release.pageUrl.startsWith("https://github.com/")) runCatching { startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(release.pageUrl))) }
            }
            .setNegativeButton("Agora não") { _, _ -> updatePrefs.edit().putString("dismissed", release.tag).apply(); updateBanner.visibility = View.GONE }.create()
        dialog.show()
        dialog.window?.setBackgroundDrawableResource(R.drawable.netra_panel)
    }

    private fun startUpdate(release: AppRelease) {
        if (downloading) return
        if (!UpdateInstaller.canInstall(this)) {
            android.app.AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert).setTitle("Permitir instalar atualizações")
                .setMessage("Para instalar a atualização, permita que o NETRA instale aplicativos (somente atualizações dele mesmo). Depois volte e toque de novo em Atualizar.")
                .setPositiveButton("Abrir configuração") { _, _ -> runCatching { startActivity(UpdateInstaller.permissionIntent(this)) } }
                .setNegativeButton("Cancelar", null).show()
            return
        }
        downloading = true
        status.text = "Baixando atualização… 0%"
        updates.execute {
            val result = runCatching { UpdateDownloader.fetch(release, java.io.File(cacheDir, "updates")) { percent ->
                runOnUiThread { if (!isFinishing && !isDestroyed) status.text = "Baixando atualização… $percent%" }
            } }
            runOnUiThread {
                downloading = false
                if (isFinishing || isDestroyed) return@runOnUiThread
                result.onSuccess { apk ->
                    status.text = "Download conferido. Confirme a instalação na tela do Android."
                    if (installReceiver == null) installReceiver = UpdateInstaller.register(this) { message -> runOnUiThread { status.text = message } }
                    runCatching { UpdateInstaller.install(this, apk) }.onFailure { status.text = "Não foi possível iniciar a instalação." }
                }.onFailure { error -> status.text = (error as? UpdateException)?.message ?: "Falha ao baixar a atualização." }
            }
        }
    }

    // ---------- Visão geral ----------

    private fun loadDashboard(quiet: Boolean = false) {
        val active = session ?: return
        runRequest("Carregando visão geral…", { active.auth.read { active.client.dashboard(it) } }, cacheKey = "dashboard", quiet = quiet, live = Live.DASHBOARD) { summary ->
            content.removeAllViews()
            selectNavigation(dashboard)
            status.text = "Visão geral · dados experimentais"
            bellDot.visibility = if (summary.openIncidents > 0) View.VISIBLE else View.GONE
            hero()
            statusCard(summary)
            statTiles(summary)
            radarCard(summary)
            sectionHeader("Módulos", null, null)
            moduleGrid(summary)
            sectionHeader("Incidentes abertos", "Ver todos") { loadList(true) }
            if (summary.incidentBriefs.isEmpty()) text("Nenhum incidente aberto na amostra.")
            else {
                val card = panel()
                summary.incidentBriefs.take(4).forEachIndexed { i, item ->
                    if (i > 0) card.addView(View(this).apply { setBackgroundColor(Palette.grid); layoutParams = LinearLayout.LayoutParams(-1, dp(1)) })
                    card.addView(eventRow(item))
                }
                content.addView(card)
            }
            chart(SampleChart.incidents(summary))
            reveal()
        }
    }

    /** Entrada escalonada dos blocos; o Android já ignora a duração se as animações estiverem desativadas. */
    private fun reveal() {
        if (quietRefresh) return          // atualização automática: sem piscar
        for (i in 0 until content.childCount) {
            val view = content.getChildAt(i)
            view.alpha = 0f
            view.translationY = dp(14).toFloat()
            view.animate().alpha(1f).translationY(0f).setStartDelay(i * 45L).setDuration(260).start()
        }
    }

    private fun icon(res: Int, size: Int = 24, color: Int = Palette.accent) = android.widget.ImageView(this).apply {
        setImageResource(res)
        imageTintList = android.content.res.ColorStateList.valueOf(color)
        importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO
        layoutParams = LinearLayout.LayoutParams(dp(size), dp(size))
    }

    private fun hero() {
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
            setBackgroundResource(R.drawable.netra_hero)
            setPadding(dp(18), dp(16), dp(14), dp(16))
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(12) }
        }
        val texts = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; layoutParams = LinearLayout.LayoutParams(0, -2, 1f) }
        texts.addView(label("Centro de Operações", 21f, Palette.text, bold = true).also { heading(it) })
        texts.addView(label("Visão geral da infraestrutura", 13f, Palette.muted).apply { setPadding(0, dp(4), 0, 0) })
        card.addView(texts)
        card.addView(android.widget.ImageView(this).apply {
            setImageResource(R.drawable.netra_rack)
            importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO
            layoutParams = LinearLayout.LayoutParams(dp(72), dp(54)).apply { marginEnd = dp(8) }
        })
        card.addView(android.widget.ImageView(this).apply {
            setImageResource(R.drawable.ic_arrow)
            imageTintList = android.content.res.ColorStateList.valueOf(Palette.accent)
            setBackgroundResource(R.drawable.netra_chip)
            setPadding(dp(11), dp(11), dp(11), dp(11))
            contentDescription = "Abrir lista de ativos"
            isClickable = true; isFocusable = true
            layoutParams = LinearLayout.LayoutParams(dp(44), dp(44))
            setOnClickListener { if (!busy) loadList(false) }
        })
        content.addView(card)
    }

    private fun sectionHeader(title: String, actionLabel: String?, action: (() -> Unit)?) {
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(0, dp(10), 0, dp(10)) }
        row.addView(label(title, 19f, Palette.text, bold = true).apply { layoutParams = LinearLayout.LayoutParams(0, -2, 1f) }.also { heading(it) })
        if (actionLabel != null && action != null) row.addView(label("$actionLabel ›", 14f, Palette.accent).apply {
            minimumHeight = dp(44); gravity = Gravity.CENTER_VERTICAL; isClickable = true; isFocusable = true
            contentDescription = "$actionLabel de $title"
            setOnClickListener { if (!busy) action() }
        })
        content.addView(row)
    }

    private fun eventRow(item: IncidentBrief) = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL
        minimumHeight = dp(56); setPadding(0, dp(8), 0, dp(8))
        val texts = LinearLayout(this@MainActivity).apply { orientation = LinearLayout.VERTICAL; layoutParams = LinearLayout.LayoutParams(0, -2, 1f) }
        texts.addView(label(item.title.ifBlank { "Sem título" }, 15f, Palette.text, bold = true))
        texts.addView(dot(DisplayLabels.severity(item.severity), Palette.severity(item.severity)).apply { textSize = 13f; setPadding(0, dp(2), 0, 0) })
        addView(texts)
        val time = TimeLabel.short(item.openedAt)
        if (time.isNotEmpty()) addView(label(time, 12f, Palette.muted))
        contentDescription = "${item.title}. Severidade ${DisplayLabels.severity(item.severity)}." + if (time.isNotEmpty()) " Aberto em $time." else ""
        isClickable = true; isFocusable = true
        setOnClickListener { if (!busy) loadDetail(true, item.id) }
    }

    private fun radarCard(summary: Dashboard) {
        val card = panel()
        card.addView(label("RADAR DE ATIVOS", 11f, Palette.accent))
        val radar = RadarView(this).apply { layoutParams = LinearLayout.LayoutParams(-1, dp(300)); show(summary.assetBriefs) }
        val selected = label("Toque em um ponto para selecionar um ativo.", 14f, Palette.muted).apply { setPadding(0, dp(10), 0, dp(4)) }
        val open = secondaryButton("Abrir ativo selecionado") {}.apply { visibility = View.GONE }
        val chips = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val options = listOf<Pair<String?, String>>(null to "Todos", "down" to "Fora do ar", "degraded" to "Degradados", "healthy" to "Saudáveis")
        val buttons = mutableListOf<Button>()
        options.forEach { (key, name) ->
            val button = chip(name) {}
            button.isSelected = key == null
            button.setOnClickListener {
                radar.filter = key
                buttons.forEach { it.isSelected = it === button }
                open.visibility = View.GONE
                selected.text = "Filtro: $name · toque em um ponto para selecionar."
            }
            buttons.add(button); chips.addView(button)
        }
        radar.onSelect = { item ->
            selected.text = "${item.name.ifBlank { "Ativo sem nome" }} · ${DisplayLabels.assetStatus(item.status)}"
            open.visibility = View.VISIBLE
            open.setOnClickListener { if (!busy) loadDetail(false, item.id) }
        }
        card.addView(HorizontalScrollView(this).apply { isHorizontalScrollBarEnabled = false; addView(chips) })
        card.addView(radar)
        card.addView(selected)
        card.addView(open)
        card.addView(label("Amostra de ${summary.sampled} de ${summary.assetTotal} ativos. Anéis internos indicam maior atenção; " +
            "a posição angular é ilustrativa e não representa a topologia.", 12f, Palette.muted).apply { setPadding(0, dp(10), 0, 0) })
        content.addView(card)
    }

    private fun statusCard(summary: Dashboard) {
        val head = Headline.from(summary)
        val color = when (head.level) { Level.OK -> Palette.accent; Level.WARN -> Palette.warn; Level.DANGER -> Palette.danger; Level.UNKNOWN -> Palette.unknown }
        val card = panel()
        val entries = listOf(
            Triple("Saudáveis", summary.healthy, Palette.status("healthy")), Triple("Degradados", summary.degraded, Palette.status("degraded")),
            Triple("Fora do ar", summary.down, Palette.status("down")),
            Triple("Desconhecidos", summary.unknown + summary.unrecognized, Palette.status("unknown")))
        val donut = DonutView(this).apply {
            layoutParams = LinearLayout.LayoutParams(dp(136), dp(136))
            show(entries.map { DonutView.Segment(it.second, it.third) }, "${summary.sampled}", "na amostra",
                "Estado dos ativos: " + entries.joinToString(", ") { "${it.first} ${it.second}" })
        }
        val side = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply { marginStart = dp(14) }
        }
        side.addView(label("INFRAESTRUTURA", 11f, Palette.accent))
        side.addView(label(head.title, 20f, color, bold = true).also { heading(it) })
        side.addView(label("${summary.assetTotal} ativos · ${summary.openIncidents} incidentes", 13f, Palette.muted).apply { setPadding(0, dp(2), 0, dp(6)) })
        entries.forEach { (name, count, c) -> side.addView(dot("$name  $count", c).apply { textSize = 12f; setPadding(0, dp(1), 0, dp(1)) }) }
        card.addView(LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; addView(donut); addView(side) })
        card.addView(label(head.detail, 12f, Palette.muted).apply { setPadding(0, dp(10), 0, 0) })
        content.addView(card)
    }

    private fun statTiles(summary: Dashboard) {
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 0, 0, dp(12)) }
        fun tile(res: Int, value: String, name: String, color: Int, description: String, action: (() -> Unit)?) = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            setBackgroundResource(R.drawable.netra_panel)
            setPadding(dp(2), dp(12), dp(2), dp(12))
            minimumHeight = dp(92)
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply { marginStart = dp(3); marginEnd = dp(3) }
            contentDescription = "$description: $value" + if (action != null) ". Toque para abrir." else ""
            addView(icon(res).apply { (layoutParams as LinearLayout.LayoutParams).bottomMargin = dp(4) })
            addView(label(value, 20f, color, bold = true).apply { gravity = Gravity.CENTER; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO })
            addView(label(name, 11f, Palette.muted).apply { gravity = Gravity.CENTER; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO })
            if (action != null) { isClickable = true; isFocusable = true; setOnClickListener { if (!busy) action() } }
        }
        row.addView(tile(R.drawable.ic_assets, "${summary.assetTotal}", "Ativos", Palette.text, "Ativos cadastrados") { loadList(false) })
        row.addView(tile(R.drawable.ic_incidents, "${summary.openIncidents}", "Incidentes",
            if (summary.openIncidents > 0) Palette.warn else Palette.text, "Incidentes abertos") { loadList(true) })
        row.addView(tile(R.drawable.ic_shield, "${summary.critical + summary.high}", "Graves", if (summary.critical + summary.high > 0) Palette.danger else Palette.text,
            "Incidentes críticos ou altos na amostra") { loadList(true) })
        row.addView(tile(R.drawable.ic_chip, if (summary.coreResponding) "Online" else "—", "Core",
            if (summary.coreResponding) Palette.accent else Palette.unknown, "Processo do Core", null))
        content.addView(row)
    }

    /** Módulos do roteiro: Firewall, Switches e Wi-Fi abrem a aba Rede (estado real da integração); os demais são planejados. */
    private fun moduleGrid(summary: Dashboard) {
        class Module(val res: Int, val name: String, val action: (() -> Unit)?, val hint: String? = null)
        fun integration(key: String): String? = if (summary.integrations[key] == "connected") null else "Configurar no Core"
        val modules = listOf(
            Module(R.drawable.ic_assets, "Ativos", { loadList(false) }), Module(R.drawable.ic_incidents, "Incidentes", { loadList(true) }),
            Module(R.drawable.ic_topology, "Topologia", null, "Planejado"),
            Module(R.drawable.ic_switch, "Switches", { loadNetwork() }, integration("unifi")),
            Module(R.drawable.ic_shield, "Firewall", { loadNetwork() }, integration("pfsense")),
            Module(R.drawable.ic_wifi, "Wi-Fi", { loadNetwork() }, integration("unifi")),
            Module(R.drawable.ic_incidents, "Diagnóstico", null, "Planejado"), Module(R.drawable.ic_target, "Sentinel", null, "Planejado"))
        modules.chunked(4).forEach { group ->
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 0, 0, dp(8)) }
            group.forEach { m ->
                val enabled = m.action != null
                row.addView(LinearLayout(this).apply {
                    orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
                    setBackgroundResource(R.drawable.netra_panel)
                    setPadding(dp(2), dp(12), dp(2), dp(10))
                    minimumHeight = dp(88)
                    layoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply { marginStart = dp(3); marginEnd = dp(3) }
                    contentDescription = if (!enabled) "${m.name}. Planejado, ainda indisponível." else "${m.name}. Abrir." + (m.hint?.let { " $it." } ?: "")
                    addView(icon(m.res, 26, if (enabled) Palette.accent else Palette.unknown).apply { (layoutParams as LinearLayout.LayoutParams).bottomMargin = dp(6) })
                    addView(label(m.name, 11f, if (enabled) Palette.text else Palette.muted).apply { gravity = Gravity.CENTER; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO })
                    m.hint?.let { addView(label(it, 9f, Palette.unknown).apply { gravity = Gravity.CENTER; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO }) }
                    if (enabled) { isClickable = true; isFocusable = true; setOnClickListener { if (!busy) m.action!!() } }
                })
            }
            content.addView(row)
        }
    }

    // ---------- Rede (pfSense e UniFi, lidos pelo Core) ----------

    private fun stateColor(state: String?) = when (state) {
        "connected" -> Palette.accent
        "not_configured", null -> Palette.unknown
        "credential_rejected", "identity_changed" -> Palette.danger
        else -> Palette.warn
    }

    private fun gatewayColor(status: String) = when (status) {
        "online" -> Palette.status("healthy"); "down" -> Palette.status("down"); "degraded" -> Palette.status("degraded"); else -> Palette.unknown
    }

    private fun deviceColor(state: String) = when (state) {
        "online" -> Palette.status("healthy"); "offline" -> Palette.status("down"); "other" -> Palette.status("degraded"); else -> Palette.unknown
    }

    private fun loadNetwork(quiet: Boolean = false) {
        val active = session ?: return
        runRequest("Consultando as integrações pelo Core…", { active.auth.read { active.client.networkSnapshot(it) } }, cacheKey = "network", quiet = quiet, live = Live.NETWORK) { snap ->
            content.removeAllViews()
            selectNavigation(network)
            status.text = "Rede · lida pelo Core, somente leitura"
            val head = panel()
            head.addView(label("REDE", 11f, Palette.accent))
            head.addView(label("pfSense e UniFi", 22f, Palette.text, bold = true).also { heading(it) })
            head.addView(label("O Core consulta os equipamentos; este app só exibe o resultado e não guarda credenciais deles.", 13f, Palette.muted)
                .apply { setPadding(0, dp(6), 0, 0) })
            content.addView(head)
            modeBanner(snap.actions)
            connectionsCard(snap)
            linkCard(snap)
            snap.pfsense?.let { pfSenseCard(it, snap.actions) }
            snap.unifi?.let { unifiCard(it, snap.actions) }
            reveal()
        }
    }

    private fun connectionsCard(snap: NetworkSnapshot) {
        sectionHeader("Conexões", null, null)
        val names = listOf("pfsense" to "pfSense", "unifi" to "UniFi Network")
        names.forEach { (key, title) ->
            val state = snap.states[key]
            content.addView(listRow(title, NetworkLabels.state(state), stateColor(state), null))
        }
        if (names.any { snap.states[it.first] != "connected" }) {
            text("Configure no computador do Core: python -m app.integrations add pfsense (ou unifi). Veja docs/operations/INTEGRACOES.md.")
        }
    }

    private fun linkCard(snap: NetworkSnapshot) {
        sectionHeader("Link / WAN", null, null)
        val card = panel()
        val color = when (snap.linkOverall) { "ok" -> Palette.accent; "degraded" -> Palette.warn; "down" -> Palette.danger; else -> Palette.unknown }
        card.addView(label(NetworkLabels.overall(snap.linkOverall), 20f, color, bold = true).also { heading(it) })
        if (snap.linkState != "connected") {
            card.addView(label("pfSense: ${NetworkLabels.state(snap.linkState)}.", 13f, Palette.muted).apply { setPadding(0, dp(6), 0, 0) })
        } else if (snap.gateways.isEmpty()) {
            card.addView(label("O pfSense não informou gateways.", 13f, Palette.muted).apply { setPadding(0, dp(6), 0, 0) })
        } else snap.gateways.forEach { g ->
            card.addView(dot("${g.name} — ${NetworkLabels.gateway(g.status)}", gatewayColor(g.status)).apply { setPadding(0, dp(10), 0, 0) })
            card.addView(label("${NetworkLabels.latency(g.latencyMs)} · ${NetworkLabels.loss(g.lossPercent)}", 13f, Palette.muted))
        }
        card.addView(label("Mostra os gateways do pfSense; não identifica a operadora nem comprova a qualidade da internet fora do firewall.", 12f, Palette.muted)
            .apply { setPadding(0, dp(10), 0, 0) })
        content.addView(card)
    }

    private fun pfSenseCard(view: PfSenseView, actions: ActionsStatus?) {
        sectionHeader("pfSense${view.version?.let { " · $it" } ?: ""}", null, null)
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 0, 0, dp(8)) }
        fun tile(name: String, value: String) = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            setBackgroundResource(R.drawable.netra_panel); setPadding(dp(2), dp(12), dp(2), dp(12))
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply { marginStart = dp(3); marginEnd = dp(3) }
            contentDescription = "$name: $value"
            addView(label(value, 17f, Palette.text, bold = true).apply { gravity = Gravity.CENTER; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO })
            addView(label(name, 11f, Palette.muted).apply { gravity = Gravity.CENTER; importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO })
        }
        row.addView(tile("CPU", NetworkLabels.percent(view.cpu)))
        row.addView(tile("Memória", NetworkLabels.percent(view.memory)))
        row.addView(tile("Temp.", view.temperature?.let { String.format(java.util.Locale.forLanguageTag("pt-BR"), "%.0f °C", it) } ?: "—"))
        row.addView(tile("Ativo há", NetworkLabels.uptime(view.uptimeSeconds)))
        content.addView(row)
        val card = panel()
        card.addView(label("INTERFACES", 11f, Palette.accent))
        if (view.interfaces.isEmpty()) card.addView(label("Sem informação.", 13f, Palette.muted))
        view.interfaces.forEach { card.addView(dot("${it.name} — ${if (it.up) "ativa" else "inativa"}", if (it.up) Palette.accent else Palette.warn)) }
        val stopped = view.services.filter { it.enabled == true && it.running == false }
        card.addView(label("SERVIÇOS", 11f, Palette.accent).apply { setPadding(0, dp(12), 0, 0) })
        card.addView(label(if (view.services.isEmpty()) "Sem informação." else if (stopped.isEmpty()) "Nenhum serviço habilitado está parado."
            else "Parados: " + stopped.joinToString(", ") { it.name }, 14f, if (stopped.isEmpty()) Palette.muted else Palette.warn))
        // Atalhos de controle: só aparecem se o Core permitir (modo de interação, ação habilitada e chave de ação).
        val restart = actions?.usable("pfsense.service.restart")
        val reboot = actions?.usable("pfsense.system.reboot")
        if (restart != null || reboot != null) {
            card.addView(label("ATALHOS", 11f, Palette.accent).apply { setPadding(0, dp(12), 0, 0) })
            val row = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
            val flow = HorizontalScrollView(this).apply { isHorizontalScrollBarEnabled = false }
            val line = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            if (restart != null) view.services.filter { it.name in pfSenseServices }.forEach { s ->
                line.addView(smallAction("Reiniciar ${s.name}", false) { startAction(restart, mapOf("service" to s.name)) })
            }
            if (reboot != null) line.addView(smallAction("Reiniciar pfSense", true) { startAction(reboot, emptyMap()) })
            flow.addView(line); row.addView(flow); card.addView(row)
        }
        content.addView(card)
    }

    private fun unifiCard(view: UnifiView, actions: ActionsStatus?) {
        sectionHeader("UniFi · ${view.site}${view.version?.let { " · $it" } ?: ""}", null, null)
        val card = panel()
        card.addView(label("CLIENTES", 11f, Palette.accent))
        card.addView(label("${view.clientsTotal} conectados · ${view.wired} com fio · ${view.wireless} sem fio", 15f, Palette.text).apply { setPadding(0, dp(4), 0, dp(8)) })
        card.addView(label("DISPOSITIVOS · ${view.devicesTotal}", 11f, Palette.accent))
        if (view.devices.isEmpty()) card.addView(label("Nenhum dispositivo informado.", 13f, Palette.muted))
        view.devices.take(20).forEach { d ->
            card.addView(dot("${d.name} — ${NetworkLabels.device(d.state)}", deviceColor(d.state)).apply { setPadding(0, dp(8), 0, 0) })
            val details = listOfNotNull(d.model, d.firmware?.let { "fw $it" }, if (d.updatable == true) "atualização disponível" else null,
                d.cpu?.let { "CPU ${NetworkLabels.percent(it)}" }, d.memory?.let { "mem ${NetworkLabels.percent(it)}" })
            if (details.isNotEmpty()) card.addView(label(details.joinToString(" · "), 12f, Palette.muted))
            val id = d.id
            val restart = actions?.usable("unifi.device.restart")
            val power = actions?.usable("unifi.port.powercycle")
            if (id != null && d.state == "online" && (restart != null || power != null)) {
                val line = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
                if (restart != null) line.addView(smallAction("Reiniciar", true) { startAction(restart, mapOf("device_id" to id)) })
                if (power != null) line.addView(smallAction("Ciclar PoE…", false) { askPort(power, id, d.name) })
                card.addView(HorizontalScrollView(this).apply { isHorizontalScrollBarEnabled = false; addView(line) })
            }
        }
        if (view.devices.size > 20) card.addView(label("e mais ${view.devices.size - 20} dispositivos.", 12f, Palette.muted).apply { setPadding(0, dp(6), 0, 0) })
        card.addView(secondaryButton("Ver clientes conectados") { if (!busy) loadUnifiClients() })
        content.addView(card)
    }

    private fun loadUnifiClients() {
        val active = session ?: return
        runRequest("Carregando clientes…", { active.auth.read { active.client.unifiClients(it) } }, cacheKey = "unifi-clients", keepContent = false) { response ->
            content.removeAllViews()
            selectNavigation(network)
            status.text = "Clientes do UniFi · lidos pelo Core"
            sectionHeader("Clientes conectados", null, null)
            val rows = response.optJSONArray("data")
            if (response.optString("state") != "connected" || rows == null) text("UniFi: ${NetworkLabels.state(response.optString("state"))}.")
            else if (rows.length() == 0) text("Nenhum cliente conectado.")
            else for (i in 0 until minOf(rows.length(), 100)) {
                val c = rows.getJSONObject(i)
                val kind = when (c.optString("type")) { "wired" -> "com fio"; "wireless" -> "sem fio"; else -> "outro" }
                val since = TimeLabel.short(c.optString("connected_at")).ifEmpty { null }
                val details = listOfNotNull(kind, c.optString("ip_address").takeIf { it.isNotEmpty() && it != "null" },
                    c.optString("uplink").takeIf { it.isNotEmpty() && it != "null" }?.let { "via $it" }, since?.let { "desde $it" })
                content.addView(listRow(c.optString("name").ifBlank { "Sem nome" }, details.joinToString(" · "), Palette.unknown, null))
            }
            if ((rows?.length() ?: 0) > 100) text("Mostrando os primeiros 100.")
            content.addView(secondaryButton("Voltar à rede") { loadNetwork() })
        }
    }

    // ---------- Controle (ações pelo Core; o app só pede e exibe) ----------

    private val pfSenseServices = listOf("dhcpd", "unbound", "ntpd", "dpinger", "syslogd")

    private fun <T> background(work: () -> T, done: (Result<T>) -> Unit) {
        val current = generation
        worker.execute {
            val result = runCatching(work)
            runOnUiThread { if (current == generation && !isFinishing && !isDestroyed) done(result) }
        }
    }

    private fun modeBanner(actions: ActionsStatus?) {
        val card = panel()
        if (actions == null) {
            card.addView(label("CONTROLE", 11f, Palette.accent))
            card.addView(label("Estado do controle indisponível", 16f, Palette.muted, bold = true))
        } else {
            val usable = actions.actions.count { it.enabled && it.credentialConfigured }
            card.addView(label("MODO DE OPERAÇÃO", 11f, Palette.accent))
            card.addView(dot(if (actions.interactive) "Modo de interação ativo · $usable ação(ões) utilizável(is)" else "Modo somente leitura",
                if (actions.interactive) Palette.warn else Palette.accent).apply { textSize = 16f })
            card.addView(label(if (actions.interactive) "Cada ação pede sua senha e mostra o impacto antes de executar. Quem desliga o modo é a Central, no computador do Core."
                else "Para controlar pfSense e UniFi, ative o modo de interação e habilite ações na Central de Comando, no computador do Core.",
                12f, Palette.muted).apply { setPadding(0, dp(6), 0, 0) })
            if (actions.interactive) card.addView(secondaryButton("Histórico de ações") { if (!busy) loadExecutions() })
        }
        content.addView(card)
    }

    private fun smallAction(text: String, danger: Boolean, action: () -> Unit) = Button(this).apply {
        this.text = text; isAllCaps = false; textSize = 12f; minHeight = dp(44); minimumHeight = dp(44); minWidth = 0; minimumWidth = 0
        setPadding(dp(12), 0, dp(12), 0)
        setTextColor(if (danger) Palette.danger else Palette.text)
        setBackgroundResource(R.drawable.netra_chip)
        layoutParams = LinearLayout.LayoutParams(-2, -2).apply { marginEnd = dp(8); topMargin = dp(8) }
        setOnClickListener { if (!busy) action() }
    }

    /** Passo 1: o Core resolve o alvo e descreve o impacto (nada é executado ainda). */
    private fun startAction(info: ActionInfo, params: Map<String, Any>) {
        val active = session ?: return
        runRequest("Verificando o alvo…", { active.auth.read { active.client.previewAction(it, info.id, params) } }, keepContent = true) { json ->
            status.text = "Rede · lida pelo Core"
            showPreview(info, PreviewView.parse(json))
        }
    }

    /** Passo 2: senha (reautenticação) e, nas ações de alto impacto, digitar o nome do alvo. */
    private fun showPreview(info: ActionInfo, preview: PreviewView) {
        val active = session ?: return
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(8), dp(20), dp(4)) }
        fun line(text: String, size: Float, color: Int, bold: Boolean = false) = box.addView(label(text, size, color, bold).apply { setPadding(0, dp(6), 0, 0) })
        line(ActionLabels.tier(preview.tier), 11f, if (preview.tier == "T2") Palette.danger else Palette.accent, true)
        line("Alvo: ${preview.targetLabel}", 16f, Palette.text, true)
        line(preview.impact, 14f, Palette.muted)
        line("Reversão: ${preview.reversal}", 13f, Palette.muted)
        preview.unvalidated?.let { line("Atenção: ainda não confirmado no seu equipamento. $it", 13f, Palette.warn) }
        preview.checks.forEach { (ok, text) -> line((if (ok) "✓ " else "✗ ") + text, 13f, if (ok) Palette.accent else Palette.danger) }
        val message = label("", 13f, Palette.danger).apply { setPadding(0, dp(8), 0, 0) }
        var password: EditText? = null
        var typed: EditText? = null
        if (preview.ok && preview.previewId != null) {
            password = EditText(this).apply {
                hint = "Sua senha de administrador"; contentDescription = "Senha de administrador para confirmar"
                inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
                importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO; setSingleLine(true)
                setTextColor(Palette.text); setHintTextColor(Color.rgb(168, 189, 181)); setBackgroundResource(R.drawable.netra_field); setPadding(dp(14), 0, dp(14), 0); minHeight = dp(52)
                layoutParams = LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(12) }
            }
            box.addView(password)
            if (preview.typed) {
                typed = EditText(this).apply {
                    hint = "Digite exatamente: ${preview.targetLabel}"; contentDescription = "Confirme digitando o nome do alvo"
                    importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO; setSingleLine(true)
                    setTextColor(Palette.text); setHintTextColor(Color.rgb(168, 189, 181)); setBackgroundResource(R.drawable.netra_field); setPadding(dp(14), 0, dp(14), 0); minHeight = dp(52)
                    layoutParams = LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(10) }
                }
                box.addView(typed)
            }
        } else {
            preview.reasons.forEach { line(it, 14f, Palette.warn) }
        }
        box.addView(message)
        val builder = android.app.AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle(preview.title).setView(ScrollView(this).apply { addView(box) }).setNegativeButton("Cancelar", null)
        if (preview.ok && preview.previewId != null) builder.setPositiveButton("Executar", null)
        val dialog = builder.create()
        dialog.show()
        trackDialog(dialog)
        dialog.window?.setBackgroundDrawableResource(R.drawable.netra_panel)
        val idempotencyKey = java.util.UUID.randomUUID().toString()   // reenvio após falha de rede não duplica a ação
        dialog.getButton(android.app.AlertDialog.BUTTON_POSITIVE)?.setOnClickListener { button ->
            val pw = password?.text?.toString().orEmpty()
            val confirm = typed?.text?.toString()
            password?.text?.clear()
            if (pw.isEmpty()) { message.text = "Informe sua senha."; return@setOnClickListener }
            if (preview.typed && confirm.isNullOrEmpty()) { message.text = "Digite o nome do alvo para confirmar."; return@setOnClickListener }
            button.isEnabled = false
            message.setTextColor(Palette.muted); message.text = "Executando…"
            background({ active.auth.read { active.client.executeAction(it, preview.previewId!!, pw, confirm, idempotencyKey) } }) { result ->
                result.onSuccess { dialog.dismiss(); watchExecution(info, ExecutionView.parse(it)) }
                    .onFailure { error ->
                        message.setTextColor(Palette.danger); message.text = ActionLabels.failure(error)
                        if (error is CoreClient.Failure && error.status == 401) dialog.dismiss() else button.isEnabled = true
                    }
            }
        }
    }

    /** Mostra o resultado no topo da tela e acompanha a verificação feita pelo Core. */
    private fun watchExecution(info: ActionInfo, first: ExecutionView) {
        liveHold = true                      // o resultado da ação fica na tela até o operador navegar
        val card = panel()
        val title = label(first.title, 16f, Palette.text, true)
        val state = label("", 14f, Palette.muted)
        val detail = label("", 12f, Palette.muted)
        card.addView(label("AÇÃO", 11f, Palette.accent)); card.addView(title)
        card.addView(label(first.target, 13f, Palette.muted)); card.addView(state); card.addView(detail)
        content.addView(card, 0)
        content.scrollTo(0, 0)
        var polls = 0
        fun show(view: ExecutionView) {
            state.text = ActionLabels.status(view.status)
            state.setTextColor(when (view.status) { "verified" -> Palette.accent; "failed" -> Palette.danger; "unverified" -> Palette.warn; else -> Palette.muted })
            detail.text = view.detail.orEmpty()
        }
        fun poll(view: ExecutionView) {
            show(view)
            if (view.finished(info.verified) || ++polls > 70 || !card.isAttachedToWindow) return
            card.postDelayed({
                val active = session ?: return@postDelayed
                background({ active.auth.read { active.client.actionExecution(it, view.id) } }) { result ->
                    result.onSuccess { poll(ExecutionView.parse(it)) }.onFailure { detail.text = ActionLabels.failure(it) }
                }
            }, 3000)
        }
        poll(first)
    }

    private fun loadExecutions() {
        val active = session ?: return
        runRequest("Carregando o histórico…", { active.auth.read { active.client.actionExecutions(it) } }) { response ->
            content.removeAllViews()
            selectNavigation(network)
            status.text = "Histórico de ações · lido pelo Core"
            sectionHeader("Histórico de ações", null, null)
            val rows = response.optJSONArray("data")
            if (rows == null || rows.length() == 0) text("Nenhuma ação executada ainda.")
            else for (i in 0 until rows.length()) {
                val e = ExecutionView.parse(rows.getJSONObject(i))
                val color = when (e.status) { "verified" -> Palette.accent; "failed" -> Palette.danger; "unverified" -> Palette.warn; else -> Palette.unknown }
                content.addView(listRow("${e.title} — ${e.target}", ActionLabels.status(e.status) + (e.detail?.let { " · $it" } ?: ""), color, null))
            }
            content.addView(secondaryButton("Voltar à rede") { loadNetwork() })
        }
    }

    private fun askPort(info: ActionInfo, deviceId: String, deviceName: String) {
        val input = EditText(this).apply {
            hint = "Número da porta (1 a 128)"; inputType = android.text.InputType.TYPE_CLASS_NUMBER; setSingleLine(true)
            setTextColor(Palette.text); setHintTextColor(Color.rgb(168, 189, 181)); setPadding(dp(16), dp(8), dp(16), dp(8))
        }
        val dialog = android.app.AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
            .setTitle("Ciclar PoE · $deviceName").setView(input).setNegativeButton("Cancelar", null)
            .setPositiveButton("Continuar") { _, _ ->
                val port = input.text.toString().toIntOrNull()
                if (port == null || port !in 1..128) status.text = "Porta inválida (1 a 128)." else startAction(info, mapOf("device_id" to deviceId, "port" to port))
            }.create()
        dialog.show()
        trackDialog(dialog)
    }

    // ---------- Listas ----------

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
                if (showIncidents) Triple(id, item.getString("title"), item.optString("severity"))
                else Triple(id, item.getString("name"), item.optString("status"))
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
            for ((id, title, raw) in rows) {
                val stateLabel = if (showIncidents) DisplayLabels.severity(raw) else DisplayLabels.assetStatus(raw)
                val color = if (showIncidents) Palette.severity(raw) else Palette.status(raw)
                content.addView(listRow(title, stateLabel, color) { loadDetail(showIncidents, id) })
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

    // ---------- Detalhe ----------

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
            if (showIncident) showIncidentDetail(detail) else showAssetDetail(id, detail, metrics)
            content.addView(secondaryButton("Voltar") { loadList(showIncident) })
        }
    }

    private fun showAssetDetail(id: String, item: JSONObject, metrics: JSONObject?) {
        val state = item.optString("status")
        val head = panel()
        head.addView(label(item.optString("name"), 22f, Palette.text, bold = true).also { heading(it) })
        head.addView(dot(DisplayLabels.assetStatus(state), Palette.status(state)).apply { setPadding(0, dp(8), 0, dp(4)) })
        head.addView(label("Tipo: ${item.optString("type")} · Origem: ${item.optString("source")}", 13f, Palette.muted))
        head.addView(label("Última observação: ${if (item.isNull("last_seen_at")) "sem informação" else item.optString("last_seen_at")}", 13f, Palette.muted))
        content.addView(head)

        val values = metrics?.optJSONObject("metrics")
        val names = MetricSeries.KNOWN.filter { values?.has(it) == true }
        if (values == null || names.isEmpty()) {
            val card = panel(); card.addView(label("Sem métricas disponíveis.", 14f, Palette.muted)); content.addView(card)
        } else {
            sectionTitle("Métricas atuais")
            names.chunked(2).forEach { pair ->
                val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, 0, 0, dp(8)) }
                pair.forEach { name ->
                    val v = values.getJSONObject(name)
                    row.addView(LinearLayout(this).apply {
                        orientation = LinearLayout.VERTICAL; setBackgroundResource(R.drawable.netra_panel); setPadding(dp(14), dp(12), dp(14), dp(12))
                        layoutParams = LinearLayout.LayoutParams(0, -2, 1f).apply { marginStart = dp(4); marginEnd = dp(4) }
                        addView(label(DisplayLabels.metric(name), 12f, Palette.muted))
                        addView(label(ChartMath.format(v.getDouble("value"), v.optString("unit")), 20f, Palette.text, bold = true))
                    })
                }
                content.addView(row)
            }
            if (!metrics.isNull("captured_at")) text("Captura: ${metrics.optString("captured_at")} (dados sintéticos podem estar antigos)")
            historyCard(id, names)
        }

        val interfaces = item.optJSONArray("interfaces")
        sectionTitle("Interfaces${if (interfaces == null) "" else " · ${interfaces.length()}"}")
        if (interfaces == null || interfaces.length() == 0) text("Sem informação.")
        else for (i in 0 until interfaces.length()) {
            val port = interfaces.getJSONObject(i)
            content.addView(listRow(port.optString("name"), port.optString("status"), Palette.unknown, null))
        }
        val services = item.optJSONArray("services")
        sectionTitle("Serviços${if (services == null) "" else " · ${services.length()}"}")
        if (services == null || services.length() == 0) text("Sem informação.")
        else for (i in 0 until services.length()) {
            val service = services.getJSONObject(i)
            content.addView(listRow(service.optString("name"), service.optString("state"), Palette.unknown, null))
        }
    }

    /** Histórico real da métrica escolhida; arraste o dedo no gráfico para ler cada amostra. */
    private fun historyCard(id: String, names: List<String>) {
        sectionTitle("Histórico")
        val card = panel()
        val holder = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; minimumHeight = dp(210) }
        var metric = names.first()
        var hours = 24
        fun reload() = loadSeries(id, metric, hours, holder)
        fun group(entries: List<Pair<String, () -> Unit>>, firstSelected: Int): HorizontalScrollView {
            val buttons = mutableListOf<Button>()
            val line = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            entries.forEachIndexed { index, (name, pick) ->
                val button = chip(name) {}
                button.isSelected = index == firstSelected
                button.setOnClickListener {
                    if (busy) return@setOnClickListener
                    pick(); buttons.forEach { it.isSelected = it === button }; reload()
                }
                buttons.add(button); line.addView(button)
            }
            return HorizontalScrollView(this).apply { isHorizontalScrollBarEnabled = false; addView(line) }
        }
        card.addView(group(names.map { n -> DisplayLabels.metric(n) to { metric = n } }, 0))
        card.addView(group(listOf("1 h" to { hours = 1 }, "24 h" to { hours = 24 }, "7 dias" to { hours = 168 }), 1))
        card.addView(holder)
        card.addView(label("Arraste no gráfico para ler cada amostra.", 12f, Palette.muted))
        content.addView(card)
        reload()
    }

    private fun loadSeries(id: String, metric: String, hours: Int, holder: LinearLayout) {
        val active = session ?: return
        runRequest("Carregando histórico…", { active.auth.read { active.client.metricSeries(it, id, metric, hours) } },
            cacheKey = "series:$id:$metric:$hours", keepContent = true) { series ->
            holder.removeAllViews()
            status.text = "Detalhe do ativo"
            if (series.isEmpty) text("Sem amostras nesta janela de tempo.", holder)
            else holder.addView(LineChartView(this).apply {
                layoutParams = LinearLayout.LayoutParams(-1, dp(210))
                show(series, DisplayLabels.metric(metric))
            })
        }
    }

    private fun showIncidentDetail(item: JSONObject) {
        val severity = item.optString("severity")
        val head = panel()
        head.addView(label(item.optString("title"), 22f, Palette.text, bold = true).also { heading(it) })
        head.addView(dot("Severidade ${DisplayLabels.severity(severity)}", Palette.severity(severity)).apply { setPadding(0, dp(8), 0, dp(4)) })
        head.addView(label("Estado: ${DisplayLabels.incidentStatus(item.optString("status"))} · Abertura: ${item.optString("opened_at")}", 13f, Palette.muted))
        content.addView(head)
        sectionTitle("Linha do tempo")
        val events = item.optJSONArray("events")
        if (events == null || events.length() == 0) text("Sem eventos disponíveis.")
        else for (i in 0 until events.length()) {
            val event = events.getJSONObject(i)
            val card = panel(8)
            card.addView(label(event.optString("created_at") + " · " + event.optString("type"), 12f, Palette.accent))
            card.addView(label(event.optString("message"), 14f, Palette.text).apply { setPadding(0, dp(4), 0, 0) })
            content.addView(card)
        }
    }

    // ---------- Componentes visuais ----------

    private fun label(value: String, size: Float, color: Int, bold: Boolean = false) = TextView(this).apply {
        text = value; textSize = size; setTextColor(color)
        if (bold) setTypeface(null, Typeface.BOLD)
    }

    private fun panel(bottom: Int = 12) = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setBackgroundResource(R.drawable.netra_panel)
        setPadding(dp(18), dp(16), dp(18), dp(16))
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(bottom) }
    }

    /** Texto com marcador colorido; a cor nunca é a única informação (o estado vem em texto). */
    private fun dot(value: String, color: Int) = TextView(this).apply {
        textSize = 14f; setTextColor(Palette.text)
        text = SpannableString("● $value").apply { setSpan(ForegroundColorSpan(color), 0, 1, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE) }
        setPadding(0, dp(4), 0, dp(4))
    }

    private fun chip(name: String, action: View.OnClickListener) = Button(this).apply {
        text = name; isAllCaps = false; textSize = 12f; minWidth = 0; minimumWidth = 0; minHeight = dp(44); minimumHeight = dp(44)
        setPadding(dp(14), 0, dp(14), 0)
        setTextColor(resources.getColorStateList(R.color.netra_nav_text, theme))
        setBackgroundResource(R.drawable.netra_chip)
        layoutParams = LinearLayout.LayoutParams(-2, -2).apply { marginEnd = dp(8); topMargin = dp(8); bottomMargin = dp(4) }
        setOnClickListener(action)
    }

    /** Linha de lista: título, estado em texto e marcador colorido; clicável quando [action] existe. */
    private fun listRow(title: String, state: String, color: Int, action: (() -> Unit)?) = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setBackgroundResource(R.drawable.netra_panel)
        setPadding(dp(16), dp(12), dp(16), dp(12))
        minimumHeight = dp(56)
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(8) }
        addView(label(title.ifBlank { "Sem nome" }, 16f, Palette.text, bold = true))
        addView(dot(state, color).apply { setPadding(0, dp(2), 0, 0); textSize = 13f })
        contentDescription = "$title. $state." + if (action != null) " Toque para abrir." else ""
        if (action != null) { isClickable = true; isFocusable = true; setOnClickListener { if (!busy) action() } }
    }

    private fun text(value: String, parent: LinearLayout = content, title: Boolean = false) {
        parent.addView(TextView(this).apply {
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
        listOf(dashboard, assets, network, incidents).forEach { button ->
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

    private fun signOut() {
        val active = session ?: return
        session = null
        store?.clear()
        cache.clear()
        resetPages()
        generation++
        liveScreen = Live.NONE
        liveHandler.removeCallbacks(liveTick)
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
                                     cacheKey: String? = null, keepContent: Boolean = false, quiet: Boolean = false,
                                     live: Live = Live.NONE, done: (T) -> Unit) {
        if (busy) return
        busy = true
        controls()
        if (!quiet) {
            status.text = message
            if (!keepContent) { liveScreen = live; liveHold = false; liveFailures = 0 }
        }
        val current = generation
        worker.execute {
            val result = runCatching(work)
            result.getOrNull()?.let { if (cacheKey != null) cache.put(cacheKey, it, System.currentTimeMillis()) }
            val stale = if (!quiet && result.isFailure && cacheKey != null && ResponseCache.mayServeStale(result.exceptionOrNull()!!))
                cache.get(cacheKey, System.currentTimeMillis()) else null
            runOnUiThread {
                if (current != generation || isFinishing || isDestroyed) return@runOnUiThread
                busy = false
                if (quiet) {
                    result.fold(onSuccess = {
                        val keep = scroll.scrollY
                        quietRefresh = true
                        try { done(it); liveFailures = 0; liveLast = System.currentTimeMillis(); stampLive() }
                        catch (_: Exception) { liveFailures++; stampLive(failed = true) }
                        finally { quietRefresh = false }
                        scroll.post { scroll.scrollTo(0, keep) }
                    }, onFailure = { error ->
                        if (error is SessionExpired || (error is CoreClient.Failure && error.status == 401)) expireSession()
                        else { liveFailures++; stampLive(failed = true) }     // mantém a tela com a última leitura boa
                    })
                    controls()
                    liveSchedule()
                    return@runOnUiThread
                }
                if (stale != null) {
                    try {
                        done(stale.value as T)
                        val time = java.text.DateFormat.getTimeInstance(java.text.DateFormat.SHORT).format(java.util.Date(stale.savedAt))
                        status.text = "Sem conexão · dados de $time, podem estar desatualizados.\n${status.text}"
                    } catch (_: Exception) { status.text = "Resposta do Core inválida." }
                    liveFailures++
                    controls()
                    liveSchedule()
                    return@runOnUiThread
                }
                result.fold(onSuccess = {
                    try {
                        done(it)
                        if (live != Live.NONE) { liveLast = System.currentTimeMillis(); stampLive() }
                    } catch (_: Exception) { status.text = "Resposta do Core inválida." }
                }, onFailure = { error ->
                    if (onFailure != null) onFailure()
                    else if (error is SessionExpired || (error is CoreClient.Failure && error.status == 401)) expireSession()
                    else {
                        if (!keepContent) content.removeAllViews()
                        status.text = ActionLabels.failure(error)
                        if (live != Live.NONE) liveFailures++
                    }
                })
                controls()
                liveSchedule()
            }
        }
    }

    // ---------- Atualização automática ("ao vivo") das telas de leitura ----------

    override fun onResume() {
        super.onResume()
        inForeground = true
        if (session != null && liveScreen != Live.NONE && LiveRefresh.due(liveSeconds, liveFailures, liveLast, System.currentTimeMillis())) liveRun() else liveSchedule()
    }

    override fun onPause() {
        inForeground = false
        liveHandler.removeCallbacks(liveTick)      // em segundo plano o app não consulta o Core
        super.onPause()
    }

    private fun liveSchedule() {
        liveHandler.removeCallbacks(liveTick)
        if (!inForeground || session == null || liveScreen == Live.NONE || liveSeconds == 0) return
        liveHandler.postDelayed(liveTick, LiveRefresh.delayMs(liveSeconds, liveFailures))
    }

    private fun liveRun() {
        if (session == null || !inForeground || liveScreen == Live.NONE) return
        if (busy || liveHold || openDialogs > 0) { liveSchedule(); return }     // não interrompe o operador; tenta de novo no próximo intervalo
        when (liveScreen) {
            Live.DASHBOARD -> loadDashboard(quiet = true)
            Live.NETWORK -> loadNetwork(quiet = true)
            Live.NONE -> {}
        }
    }

    /** Segunda linha do status: quando foi a última leitura e o intervalo. */
    private fun stampLive(failed: Boolean = false) {
        val base = status.text.toString().lineSequence().firstOrNull().orEmpty()
        val time = java.text.DateFormat.getTimeInstance().format(java.util.Date(liveLast))
        val tail = when {
            failed -> "Sem resposta do Core; última leitura às $time. Tentando de novo em ${LiveRefresh.delayMs(liveSeconds, liveFailures) / 1000} s."
            liveSeconds == 0 -> "Atualizado às $time · atualização automática desligada"
            else -> "Atualizado às $time · ao vivo a cada $liveSeconds s"
        }
        status.text = "$base\n$tail"
    }

    private fun trackDialog(dialog: android.app.Dialog) {
        openDialogs++
        dialog.setOnDismissListener { openDialogs = maxOf(0, openDialogs - 1) }
    }

    private fun expireSession() {
        session = null
        cache.clear()
        resetPages()
        liveScreen = Live.NONE
        liveHandler.removeCallbacks(liveTick)
        content.removeAllViews()
        status.text = "Autenticação inválida ou expirada. Entre novamente."
    }

    override fun onDestroy() {
        liveHandler.removeCallbacks(liveTick)
        UpdateInstaller.unregister(this, installReceiver)
        updates.shutdownNow()
        generation++
        session = null
        password.text.clear()
        worker.shutdownNow()
        super.onDestroy()
    }
}
