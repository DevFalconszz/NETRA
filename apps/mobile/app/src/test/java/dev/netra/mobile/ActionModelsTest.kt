package dev.netra.mobile

import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.assertThrows
import org.junit.Test
import javax.net.ssl.HttpsURLConnection

class ActionModelsTest {
    private val status = JSONObject("""{"mode":"interactive","changed_at":null,"actions":[
        {"id":"unifi.device.restart","integration":"unifi","title":"Reiniciar dispositivo UniFi","tier":"T2","impact":"x","params":["device_id"],
         "cooldown_seconds":600,"hourly_limit":3,"reversal":"y","verified":true,"unvalidated":null,"enabled":true,"credential_configured":true},
        {"id":"pfsense.wol.send","integration":"pfsense","title":"WoL","tier":"T1","impact":"x","params":[],"cooldown_seconds":60,"hourly_limit":20,
         "reversal":"y","verified":false,"unvalidated":null,"enabled":true,"credential_configured":false},
        {"id":"pfsense.service.restart","integration":"pfsense","title":"Serviço","tier":"T1","impact":"x","params":[],"cooldown_seconds":1,"hourly_limit":1,
         "reversal":"y","verified":true,"unvalidated":"não validado","enabled":false,"credential_configured":true}]}""")

    @Test fun usableRequiresInteractiveEnabledAndCredential() {
        val parsed = ActionsStatus.parse(status)!!
        assertTrue(parsed.interactive)
        assertEquals("T2", parsed.usable("unifi.device.restart")!!.tier)
        assertNull(parsed.usable("pfsense.wol.send"))             // sem chave de ação
        assertNull(parsed.usable("pfsense.service.restart"))      // não habilitada
        assertNull(parsed.usable("inexistente"))
        assertNull(ActionsStatus.parse(null))
        assertFalse(ActionsStatus.parse(JSONObject("""{"mode":"read_only","actions":[]}"""))!!.interactive)
        assertFalse(ActionsStatus.parse(JSONObject("""{"mode":"???"}"""))!!.interactive)   // desconhecido nunca é interação
    }

    @Test fun previewParsingKeepsTypedConfirmationSafeByDefault() {
        val ok = PreviewView.parse(JSONObject("""{"ok":true,"action_id":"a","title":"T","tier":"T2","target_label":"SW","impact":"i","reversal":"r",
            "requires_typed_confirmation":true,"unvalidated":null,"checks":[{"ok":true,"text":"c1"},{"ok":false,"text":"c2"}],"reasons":["motivo"],
            "preview_id":"abc12345","expires_in":120}"""))
        assertTrue(ok.ok && ok.typed); assertEquals("abc12345", ok.previewId); assertEquals(listOf(true to "c1", false to "c2"), ok.checks)
        val sparse = PreviewView.parse(JSONObject("""{"ok":false,"preview_id":null}"""))
        assertFalse(sparse.ok); assertNull(sparse.previewId); assertTrue(sparse.typed)   // ausência de campo: exige digitação (mais seguro)
    }

    @Test fun executionFinishedLogicDependsOnVerification() {
        fun view(status: String) = ExecutionView("i", "a", "t", "x", status, null)
        assertFalse(view("executing").finished(false)); assertFalse(view("sent").finished(true)); assertTrue(view("sent").finished(false))
        assertTrue(view("verified").finished(true)); assertTrue(view("unverified").finished(true)); assertTrue(view("failed").finished(false))
        assertEquals("Concluído e verificado", ActionLabels.status("verified"))
        assertEquals("Estado desconhecido", ActionLabels.status("novo"))
        assertEquals("ALTO IMPACTO", ActionLabels.tier("T2")); assertEquals("Efeito pequeno", ActionLabels.tier("T1"))
    }

    @Test fun failureMessagesPreferTheCoreTextWithoutLeakingAnythingElse() {
        assertEquals("Senha incorreta.", ActionLabels.failure(CoreClient.Failure(403, "reauth_failed", "Senha incorreta.")))
        assertEquals("Sessão expirada. Entre novamente.", ActionLabels.failure(CoreClient.Failure(401, null, "qualquer")))
        assertEquals("Esta conta não pode executar ações.", ActionLabels.failure(CoreClient.Failure(403)))
        assertEquals(RequestMessage.forFailure(java.io.IOException()), ActionLabels.failure(java.io.IOException()))
    }

    @Test fun clientSendsExactBodiesAndParsesCoreErrors() {
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName("localhost").build()
        val serverCertificates = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        val clientCertificates = HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build()
        val previous = HttpsURLConnection.getDefaultSSLSocketFactory()
        val server = MockWebServer()
        server.useHttps(serverCertificates.sslSocketFactory(), false)
        server.start()
        try {
            HttpsURLConnection.setDefaultSSLSocketFactory(clientCertificates.sslSocketFactory())
            server.enqueue(MockResponse().setBody("""{"ok":true,"preview_id":"abc12345"}"""))
            server.enqueue(MockResponse().setBody("""{"id":"e","status":"sent"}"""))
            server.enqueue(MockResponse().setResponseCode(403).setBody("""{"error":{"code":"reauth_failed","message":"Senha incorreta.","details":{},"trace_id":"t"}}"""))
            server.enqueue(MockResponse().setResponseCode(500).setBody("<html>erro interno com dados</html>"))
            val client = CoreClient(server.url("/api/v1").toString())
            client.previewAction("tok", "unifi.port.powercycle", mapOf("device_id" to "d", "port" to 3))
            client.executeAction("tok", "abc12345", "senha-x", null, "chave-de-idempotencia-1")
            val denied = assertThrows(CoreClient.Failure::class.java) { client.executeAction("tok", "abc12345", "errada", "SW", "chave-de-idempotencia-2") }
            val broken = assertThrows(CoreClient.Failure::class.java) { client.executeAction("tok", "abc12345", "x", null, "chave-de-idempotencia-3") }
            val preview = server.takeRequest()
            assertEquals("/api/v1/actions/preview", preview.path); assertEquals("Bearer tok", preview.getHeader("Authorization"))
            val previewBody = JSONObject(preview.body.readUtf8())
            assertEquals("unifi.port.powercycle", previewBody.getString("action_id")); assertEquals(3, previewBody.getJSONObject("params").getInt("port"))
            val exec = JSONObject(server.takeRequest().body.readUtf8())
            assertEquals(setOf("preview_id", "password", "idempotency_key"), exec.keys().asSequence().toSet())   // sem confirm_text quando nulo
            assertEquals("reauth_failed", denied.code); assertEquals("Senha incorreta.", denied.serverMessage); assertEquals(403, denied.status)
            val typed = JSONObject(server.takeRequest().body.readUtf8())
            assertEquals("SW", typed.getString("confirm_text"))
            assertNull(broken.serverMessage); assertNull(broken.code)       // corpo que não é do Core não vira texto na tela
        } finally {
            HttpsURLConnection.setDefaultSSLSocketFactory(previous)
            server.shutdown()
        }
    }
}
