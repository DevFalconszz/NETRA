package dev.netra.mobile

import java.net.URI
import java.security.MessageDigest
import java.security.SecureRandom
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import javax.net.ssl.HostnameVerifier
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLSocket
import javax.net.ssl.SSLSocketFactory
import javax.net.ssl.X509TrustManager

/** SHA-256 do SubjectPublicKeyInfo do certificado do Core (ADR 0009). */
class SpkiPin private constructor(private val bytes: ByteArray) {
    init { require(bytes.size == 32) { "Impressão digital deve ter 32 bytes." } }

    /** Formato exibido ao operador: `AB:CD:…`. */
    fun display(): String = bytes.joinToString(":") { "%02X".format(it) }

    override fun equals(other: Any?) = other is SpkiPin && MessageDigest.isEqual(bytes, other.bytes)
    override fun hashCode() = bytes.contentHashCode()
    override fun toString() = "SpkiPin(${display().take(11)}…)"

    companion object {
        fun of(certificate: X509Certificate) = SpkiPin(MessageDigest.getInstance("SHA-256").digest(certificate.publicKey.encoded))

        /** Aceita hexadecimal com ou sem `:`, espaços ou `-`, em qualquer caixa. */
        fun parse(text: String): SpkiPin {
            val hex = text.trim().replace(Regex("[:\\s-]"), "")
            require(Regex("[0-9A-Fa-f]{64}").matches(hex)) { "Impressão digital inválida." }
            return SpkiPin(hex.chunked(2).map { it.toInt(16).toByte() }.toByteArray())
        }
    }
}

/** A chave do servidor não é a que o operador confirmou. */
class PinMismatchException : CertificateException("A identidade do Core difere da que foi confirmada.")

/** TLS que só aceita o servidor cuja chave pública coincide com a impressão digital confirmada. */
object PinnedTls {
    /** Por fixação, nome e CA não valem; a chave é provada pelo próprio handshake. */
    val hostnameVerifier = HostnameVerifier { _, _ -> true }

    fun trustManager(pin: SpkiPin) = object : X509TrustManager {
        override fun checkServerTrusted(chain: Array<out X509Certificate>?, authType: String?) {
            if (chain.isNullOrEmpty() || SpkiPin.of(chain[0]) != pin) {
                throw PinMismatchException()
            }
        }
        override fun checkClientTrusted(chain: Array<out X509Certificate>?, authType: String?) = throw CertificateException("Sem autenticação de cliente.")
        override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
    }

    fun socketFactory(pin: SpkiPin): SSLSocketFactory =
        SSLContext.getInstance("TLS").apply { init(null, arrayOf(trustManager(pin)), SecureRandom()) }.socketFactory
}

/** Lê a impressão digital do Core fazendo só o handshake: nenhuma requisição, usuário ou senha é enviado. */
object FingerprintProbe {
    fun fetch(baseUrl: String, timeoutMillis: Int = 10_000): SpkiPin {
        val uri = URI(CoreUrl.validate(baseUrl))
        var captured: SpkiPin? = null
        val reader = object : X509TrustManager {
            override fun checkServerTrusted(chain: Array<out X509Certificate>?, authType: String?) {
                captured = chain?.firstOrNull()?.let(SpkiPin::of)
            }
            override fun checkClientTrusted(chain: Array<out X509Certificate>?, authType: String?) = Unit
            override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
        }
        val context = SSLContext.getInstance("TLS").apply { init(null, arrayOf(reader), SecureRandom()) }
        val port = if (uri.port == -1) 443 else uri.port
        (context.socketFactory.createSocket(uri.host, port) as SSLSocket).use { socket ->
            socket.soTimeout = timeoutMillis
            socket.startHandshake()
        }
        return captured ?: throw CertificateException("O servidor não apresentou certificado.")
    }
}
