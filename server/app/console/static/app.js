"use strict";
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, kids = []) => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) { if (k === "class") node.className = v; else if (k === "text") node.textContent = v; else node.setAttribute(k, v); }
  for (const kid of [].concat(kids)) node.append(kid);
  return node;
};
async function api(method, path, body) {
  const options = { method, headers: { "X-Netra-Console": "1" }, credentials: "same-origin" };
  if (body !== undefined) { options.headers["Content-Type"] = "application/json"; options.body = JSON.stringify(body); }
  try {
    const response = await fetch(path, options);
    const data = await response.json().catch(() => ({}));
    return { ok: response.ok, status: response.status, data };
  } catch (e) { return { ok: false, status: 0, data: { error: "Sem resposta da Central. Ela ainda está aberta?" } }; }
}
const setDot = (node, level) => { node.className = "dot " + (level || ""); };
const copy = async (text, button) => {
  try { await navigator.clipboard.writeText(text); const old = button.textContent; button.textContent = "Copiado"; setTimeout(() => (button.textContent = old), 1500); } catch (e) { /* sem permissão */ }
};
let current = null;

function renderState(s) {
  current = s;
  $("chip-version").textContent = "v" + s.version; $("chip-os").textContent = s.os;
  const up = s.core.running && s.core.healthy;
  $("chip-core").textContent = "Core: " + (up ? "em execução" : s.core.running ? "iniciando…" : "parado");
  $("setup-card").classList.toggle("hidden", s.setup.initialized);
  setDot($("core-dot"), up ? "ok" : s.core.running ? "warn" : "");
  $("core-text").textContent = up ? "Em execução" : s.core.running ? "Iniciando…" : "Parado";
  $("core-port").textContent = s.core.port; $("core-pid").textContent = s.core.pid || "—"; $("core-home").textContent = s.home;
  $("core-start").disabled = s.core.running || !s.setup.initialized; $("core-stop").disabled = !s.core.running; $("core-restart").disabled = !s.setup.initialized;
  const box = $("phone-addrs"); box.replaceChildren();
  if (!s.phone.addresses.length) box.append(el("p", { class: "muted", text: "Nenhum endereço de rede local encontrado. Conecte este computador à rede." }));
  s.phone.addresses.forEach((a) => { const b = el("button", { text: "Copiar" }); b.onclick = () => copy(a, b); box.append(el("div", { class: "row" }, [el("span", { class: "mono grow", text: a }), b])); });
  $("phone-fp").textContent = s.phone.fingerprint || "Disponível após a configuração inicial.";
  $("copy-fp").disabled = !s.phone.fingerprint;
  const port = s.core.port;
  const hints = { Windows: `Se o celular não conectar, libere a porta ${port} só para a rede local no Firewall do Windows (Windows Defender Firewall › Regras de entrada › Nova regra › Porta TCP ${port} › perfil Privado).`,
    Linux: `Se o celular não conectar, libere a porta ${port} só para a sua rede local (exemplo: sudo ufw allow from 192.168.0.0/24 to any port ${port} proto tcp).` };
  $("fw-hint").textContent = s.os.startsWith("Windows") ? hints.Windows : hints.Linux;
}
async function refresh() { const r = await api("GET", "/api/state"); if (r.ok) renderState(r.data); return r; }

// ---- primeiro uso ----
$("su-go").onclick = async () => {
  $("su-err").textContent = "";
  if ($("su-pass").value !== $("su-pass2").value) { $("su-err").textContent = "As senhas não coincidem."; return; }
  $("su-go").disabled = true;
  const r = await api("POST", "/api/setup", { username: $("su-user").value, password: $("su-pass").value });
  $("su-go").disabled = false;
  if (!r.ok) { $("su-err").textContent = r.data.error || "Falha na configuração."; return; }
  $("su-pass").value = ""; $("su-pass2").value = "";
  await api("POST", "/api/core/start"); await refresh(); await loadIntegrations();
};

// ---- Core ----
for (const action of ["start", "stop", "restart"]) {
  $("core-" + action).onclick = async (e) => {
    const b = e.currentTarget; b.disabled = true; $("core-err").textContent = "";
    const r = await api("POST", "/api/core/" + action);
    if (!r.ok) $("core-err").textContent = r.data.error || "Falha."; await refresh(); await loadLogs();
  };
}
$("copy-fp").onclick = (e) => current && current.phone.fingerprint && copy(current.phone.fingerprint, e.currentTarget);

// ---- integrações ----
const stateLevel = (s) => (s === "connected" ? "ok" : s === "not_configured" ? "" : s === "credential_rejected" || s === "identity_changed" ? "bad" : "warn");
function buildForm(kind) {
  const root = document.querySelector(`#int-${kind} .int-form`);
  const url = el("input", { id: `${kind}-url`, placeholder: kind === "unifi" ? "https://IP-OU-NOME:8443" : "https://IP-DO-PFSENSE", autocomplete: "off" });
  const site = kind === "unifi" ? el("input", { id: "unifi-site", placeholder: "default (opcional)", autocomplete: "off" }) : null;
  const user = kind === "unifi" ? el("input", { id: "unifi-user", placeholder: "usuário da conta local somente leitura (deixe vazio para usar chave de API)", autocomplete: "off" }) : null;
  const secret = el("input", { id: `${kind}-secret`, type: "password", autocomplete: "off", placeholder: kind === "unifi" ? "chave de API ou senha da conta local" : "chave de API (somente leitura)" });
  const fp = el("span", { class: "mono hidden", id: `${kind}-fp` });
  const confirm = el("input", { type: "checkbox", id: `${kind}-ok` });
  const confirmRow = el("label", { class: "hidden", id: `${kind}-okrow` }, [confirm, document.createTextNode(" Conferi esta impressão digital com a do painel do equipamento")]);
  const err = el("div", { class: "err", role: "alert", id: `${kind}-err` });
  const out = el("pre", { class: "log hidden", id: `${kind}-out` });
  const probe = el("button", { text: "1. Ler identidade" }), go = el("button", { class: "primary", text: "2. Conectar", disabled: "" });
  const test = el("button", { text: "Testar" }), del = el("button", { class: "danger", text: "Remover" });
  probe.onclick = async () => {
    err.textContent = ""; fp.classList.add("hidden"); confirmRow.classList.add("hidden"); confirm.checked = false; go.disabled = true;
    const r = await api("POST", "/api/integrations/probe", { url: url.value });
    if (!r.ok) { err.textContent = r.data.error || "Falha."; return; }
    fp.textContent = r.data.fingerprint; fp.classList.remove("hidden"); confirmRow.classList.remove("hidden");
  };
  confirm.onchange = () => (go.disabled = !(confirm.checked && secret.value));
  secret.oninput = () => (go.disabled = !(confirm.checked && secret.value));
  go.onclick = async () => {
    err.textContent = ""; go.disabled = true;
    const r = await api("POST", `/api/integrations/${kind}/connect`, { url: url.value, fingerprint: fp.textContent, secret: secret.value, site: site && site.value ? site.value : null, username: user && user.value ? user.value : null });
    secret.value = ""; confirm.checked = false;
    if (!r.ok) { err.textContent = r.data.error || "Falha."; return; }
    out.classList.remove("hidden"); out.textContent = "Conectado. Versão: " + (r.data.version || "não informada") + "\n" + r.data.notes.join("\n");
    await loadIntegrations();
  };
  test.onclick = async () => {
    err.textContent = ""; const r = await api("POST", `/api/integrations/${kind}/test`);
    out.classList.remove("hidden"); out.textContent = r.ok ? "OK. Versão: " + (r.data.version || "não informada") + "\n" + r.data.notes.join("\n") : (r.data.error || "Falha.");
    await loadIntegrations();
  };
  del.onclick = async () => { if (!confirmDialog(`Remover a credencial guardada de ${kind}?`)) return; await api("DELETE", `/api/integrations/${kind}`); out.classList.add("hidden"); await loadIntegrations(); };
  const akey = el("input", { id: `${kind}-akey`, type: "password", autocomplete: "off", placeholder: "chave de AÇÃO (opcional; permite escrever)" });
  const akeyGo = el("button", { text: "Guardar chave de ação" }), akeyDel = el("button", { class: "danger", text: "Remover chave de ação" });
  akeyGo.onclick = async () => {
    err.textContent = ""; const r = await api("POST", `/api/integrations/${kind}/action-key`, { secret: akey.value }); akey.value = "";
    out.classList.remove("hidden"); out.textContent = r.ok ? "Chave de ação guardada (cifrada). Ela só é usada pelas ações habilitadas." : (r.data.error || "Falha."); await loadMode();
  };
  akeyDel.onclick = async () => { await api("DELETE", `/api/integrations/${kind}/action-key`); await loadMode(); };
  const actionBox = el("div", { class: "notice" }, [document.createTextNode("Para executar ações, use uma chave de ação separada da de leitura, com os poderes mínimos necessários."), el("br"), akey, el("div", { class: "row" }, [akeyGo, akeyDel])]);
  root.replaceChildren(el("label", { for: `${kind}-url`, text: "Endereço (HTTPS)" }), url, ...(site ? [el("label", { for: "unifi-site", text: "Site" }), site] : []),
    ...(user ? [el("label", { for: "unifi-user", text: "Usuário (conta local somente leitura; vazio = chave de API)" }), user] : []),
    el("label", { for: `${kind}-secret`, text: "Chave de API (não aparece nem é registrada)" }), secret,
    el("div", { class: "row" }, [probe]), fp, confirmRow, el("div", { class: "row" }, [go, test, del]), err, out, actionBox);
}
const confirmDialog = (message) => window.confirm(message);
async function loadIntegrations() {
  const r = await api("GET", "/api/integrations"); if (!r.ok) return;
  for (const item of r.data.data) {
    const card = $("int-" + item.name); if (!card) continue;
    setDot(card.querySelector(".dot"), stateLevel(item.state));
    card.querySelector(".int-state").textContent = item.state_text + (item.version ? " · " + item.version : "");
  }
}

// ---- rede ao vivo ----
const gwText = { online: "online", down: "fora do ar", degraded: "degradado", unknown: "desconhecido" };
const num = (v, unit) => (v === null || v === undefined ? "sem medição" : String(Math.round(v * 10) / 10).replace(".", ",") + unit);
async function loadNetwork() {
  $("net-refresh").disabled = true; const r = await api("GET", "/api/network"); $("net-refresh").disabled = false;
  const body = $("net-body"); body.replaceChildren();
  if (!r.ok) { body.textContent = r.data.error || "Falha."; return; }
  $("net-when").textContent = "Atualizado às " + new Date().toLocaleTimeString("pt-BR");
  const { link, pfsense, unifi } = r.data;
  const overall = { ok: "Link sem falhas nos gateways", degraded: "Link degradado", down: "Gateway fora do ar", unknown: "Sem dados do link" }[link.overall];
  body.append(el("h3", { text: overall }));
  link.gateways.forEach((g) => body.append(el("div", { class: "gw" }, [el("span", { text: `${g.name} — ${gwText[g.status] || "desconhecido"}` }), el("span", { class: "muted", text: `${num(g.latency_ms, " ms")} · perda ${num(g.loss_percent, " %")}` })])));
  if (link.state !== "connected") body.append(el("p", { class: "muted", text: "pfSense não conectado: sem dados do link." }));
  if (unifi.data) {
    const d = unifi.data; body.append(el("h3", { text: `UniFi · ${d.site_name}` }));
    body.append(el("p", { class: "muted", text: `${d.clients.total} clientes (${d.clients.wired} com fio, ${d.clients.wireless} sem fio) · ${d.devices_total} dispositivos` }));
    d.devices.slice(0, 30).forEach((x) => body.append(el("div", { class: "gw" }, [el("span", { text: `${x.name} — ${x.state === "online" ? "online" : x.state === "offline" ? "offline" : "desconhecido"}` }), el("span", { class: "muted", text: [x.model, x.firmware && "fw " + x.firmware, x.firmware_updatable ? "atualização disponível" : null].filter(Boolean).join(" · ") })])));
  }
}
$("net-refresh").onclick = loadNetwork;

// ---- relatório ----
let lastReport = "";
for (const kind of ["pfsense", "unifi"]) {
  $("rep-" + kind).onclick = async () => {
    $("rep-out").textContent = "Consultando…"; const r = await api("POST", `/api/integrations/${kind}/report`);
    lastReport = r.ok ? JSON.stringify(r.data, null, 2) : ""; $("rep-out").textContent = r.ok ? lastReport : (r.data.error || "Falha."); $("rep-copy").disabled = !r.ok;
  };
}
$("rep-copy").onclick = (e) => lastReport && copy(lastReport, e.currentTarget);

// ---- logs ----
async function loadLogs() { const r = await api("GET", "/api/logs?lines=200"); if (r.ok) { $("log-out").textContent = r.data.lines.join("\n") || "Sem registros ainda."; } }
$("log-refresh").onclick = loadLogs;
setInterval(() => { if ($("log-auto").checked) loadLogs(); }, 3000);

// ---- backup ----
async function loadBackups() { const r = await api("GET", "/api/backups"); if (r.ok) $("bk-list").textContent = r.data.data.length ? "Backups em " + r.data.folder + ": " + r.data.data.map((b) => b.name).join(", ") : "Nenhum backup criado ainda. Pasta: " + r.data.folder; }
$("bk-go").onclick = async () => {
  $("bk-err").textContent = ""; $("bk-go").disabled = true;
  const r = await api("POST", "/api/backup", { passphrase: $("bk-pass").value, include_tls: true });
  $("bk-go").disabled = false; $("bk-pass").value = "";
  $("bk-err").textContent = r.ok ? "Backup criado: " + r.data.file : (r.data.error || "Falha."); await loadBackups();
};

// ---- início ----
buildForm("pfsense"); buildForm("unifi");
refresh().then(() => { loadIntegrations(); loadLogs(); loadBackups(); loadNetwork(); });
setInterval(refresh, 5000);


// ---- modo de interação ----
const tierLabel = { T1: "T1 · efeito pequeno", T2: "T2 · ALTO IMPACTO (digitar o alvo)" };
async function loadMode() {
  const r = await api("GET", "/api/mode"); if (!r.ok) return; const m = r.data;
  const on = m.mode === "interactive";
  setDot($("mode-dot"), on ? "warn" : "ok");
  $("mode-text").textContent = on ? "MODO DE INTERAÇÃO ATIVO · " + m.enabled.length + " ação(ões) habilitada(s)" : "Modo somente leitura";
  $("mode-panic").disabled = !on;
  const box = $("mode-actions"); box.replaceChildren();
  m.actions.forEach((a) => {
    const check = el("input", { type: "checkbox", id: "act-" + a.id }); check.checked = a.enabled;
    const hasKey = m.credentials[a.integration];
    const label = el("label", { for: "act-" + a.id }, [check, document.createTextNode(" " + a.title + " ")]);
    box.append(label, el("div", { class: "muted" }, [document.createTextNode(`${tierLabel[a.tier]} · ${a.impact} ${a.unvalidated ? "⚠ NÃO VALIDADA: " + a.unvalidated : ""} ${hasKey ? "" : "· sem chave de ação"}`)]));
  });
  loadHistory();
}
async function loadHistory() {
  const r = await api("GET", "/api/actions/history"); if (!r.ok) return;
  $("mode-history").textContent = r.data.data.length ? r.data.data.map((h) => `${h.created_at || ""}  ${h.status.padEnd(10)} ${h.title} — ${h.target_label}${h.detail ? " (" + h.detail + ")" : ""}`).join("\n") : "Nenhuma ação executada.";
}
$("mode-panic").onclick = async () => { await api("POST", "/api/mode/read-only"); await loadMode(); };
$("mode-save").onclick = async () => {
  $("mode-err").textContent = "";
  const enabled = [...document.querySelectorAll("#mode-actions input[type=checkbox]")].filter((c) => c.checked).map((c) => c.id.slice(4));
  if (!enabled.length) { $("mode-err").textContent = "Marque ao menos uma ação (ou permaneça em somente leitura)."; return; }
  if (!window.confirm("Ativar o modo de interação?\n\nO administrador poderá executar pelo app as ações marcadas, alterando equipamentos reais. Você pode voltar ao modo somente leitura a qualquer momento.")) return;
  const r = await api("POST", "/api/mode", { mode: "interactive", enabled, acknowledge: true });
  if (!r.ok) $("mode-err").textContent = r.data.error || "Falha."; await loadMode();
};
loadMode();
setInterval(loadHistory, 10000);


// ---- atualização ----
const phaseText = { checking: "Verificando…", downloading: "Baixando a atualização…", verifying: "Conferindo a soma de verificação (SHA-256)…", installing: "Instalando…", restarting: "Atualização instalada. A Central vai reiniciar e abrir uma nova aba." };
const errorText = { offline: "Sem conexão com o GitHub agora (tentaremos de novo).", rate_limited: "O GitHub limitou as consultas; tente mais tarde.", invalid_response: "Resposta inesperada do GitHub.", http_error: "O GitHub respondeu com erro." };
let updateTimer = null;
function renderUpdate(u) {
  const working = ["downloading", "verifying", "installing", "restarting"].includes(u.phase);
  $("update-card").classList.toggle("available", u.available);
  setDot($("update-dot"), u.phase === "error" ? "bad" : u.available || working ? "warn" : "ok");
  $("update-auto").checked = u.enabled;
  let text;
  if (working || u.phase === "checking") text = phaseText[u.phase];
  else if (u.phase === "error") text = "Falha na atualização";
  else if (u.available) text = `Versão ${u.latest.version} disponível (instalada: ${u.current})`;
  else text = `NETRA ${u.current}: você está na versão mais recente`;
  $("update-text").textContent = text;
  $("update-sub").textContent = u.phase === "error" ? (u.message || "") : u.last_check ? "Última verificação: " + new Date(u.last_check).toLocaleString("pt-BR") + (u.error ? " · " + (errorText[u.error] || u.error) : "") : (u.error ? errorText[u.error] || u.error : "Ainda não verificado.");
  const notes = $("update-notes"); notes.classList.toggle("hidden", !(u.available && u.latest && u.latest.notes)); if (u.latest) notes.textContent = u.latest.notes || "";
  const bar = $("update-progress"); bar.classList.toggle("hidden", !working); $("update-bar").style.width = (u.progress || 0) + "%"; bar.setAttribute("aria-valuenow", u.progress || 0);
  $("update-install").classList.toggle("hidden", !(u.available && u.can_install && !working));
  const link = $("update-link"), valid = u.available && u.latest && typeof u.latest.url === "string" && u.latest.url.startsWith("https://github.com/");
  link.classList.toggle("hidden", !(valid && !u.can_install)); if (valid) link.href = u.latest.url;
  $("update-hint").textContent = u.available && !u.can_install && u.install_hint ? u.install_hint : "A Central consulta só o GitHub oficial do NETRA, confere a soma de verificação (SHA-256) e instala somente quando você pedir. Os pacotes ainda não têm assinatura digital. A consulta revela ao GitHub apenas o seu endereço de rede.";
  $("chip-version").textContent = "v" + u.current + (u.available ? " · atualização disponível" : "");
  $("update-check").disabled = working; $("update-install").disabled = working;
  clearTimeout(updateTimer); updateTimer = setTimeout(loadUpdate, working ? 1000 : 30000);
}
async function loadUpdate() { const r = await api("GET", "/api/update"); if (r.ok) renderUpdate(r.data); else updateTimer = setTimeout(loadUpdate, 5000); }
$("update-check").onclick = async () => { $("update-err").textContent = ""; $("update-check").disabled = true; const r = await api("POST", "/api/update/check"); if (r.ok) renderUpdate(r.data); else $("update-err").textContent = r.data.error || "Falha."; };
$("update-install").onclick = async () => {
  $("update-err").textContent = "";
  if (!window.confirm("Instalar a atualização agora?\n\nA Central vai baixar o pacote oficial, conferir o SHA-256, parar o Core, instalar e reiniciar. Seus dados são preservados.")) return;
  const r = await api("POST", "/api/update/install"); if (r.ok) renderUpdate(r.data); else $("update-err").textContent = r.data.error || "Falha.";
};
$("update-auto").onchange = async (e) => { const r = await api("POST", "/api/update/settings", { enabled: e.target.checked }); if (r.ok) renderUpdate(r.data); };
loadUpdate();
