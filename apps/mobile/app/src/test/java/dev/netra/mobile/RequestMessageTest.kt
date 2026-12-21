package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.IOException
import java.net.SocketTimeoutException
import javax.net.ssl.SSLHandshakeException

class RequestMessageTest {
    @Test fun identifiesCommonFailuresWithoutLeakingDetails() {
        val cases = listOf(
            SSLHandshakeException("segredo-sintetico") to "certificado",
            SocketTimeoutException("segredo-sintetico") to "demorou",
            IOException("segredo-sintetico") to "rede",
            CoreClient.Failure(403) to "permissão",
            CoreClient.Failure(429) to "Aguarde",
            CoreClient.Failure(503) to "mais tarde",
            IllegalStateException("segredo-sintetico") to "operação",
        )
        for ((failure, expected) in cases) {
            val message = RequestMessage.forFailure(failure)
            assertTrue(message.contains(expected))
            assertFalse(message.contains("segredo-sintetico"))
        }
    }

    @Test fun unknownHttpStatusDoesNotExposeResponse() {
        assertEquals("Não foi possível concluir a operação. Tente novamente.",
            RequestMessage.forFailure(CoreClient.Failure(404)))
    }

    @Test fun changedIdentityGetsExplicitWarningEvenWhenWrapped() {
        val wrapped = SSLHandshakeException("x").apply { initCause(PinMismatchException()) }
        val message = RequestMessage.forFailure(wrapped)
        assertTrue(message.contains("identidade"))
        assertTrue(message.contains("Não entre"))
    }
}
