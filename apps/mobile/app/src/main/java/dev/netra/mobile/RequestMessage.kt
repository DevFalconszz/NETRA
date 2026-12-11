package dev.netra.mobile

import java.io.IOException
import java.net.SocketTimeoutException
import javax.net.ssl.SSLException

/** Mensagens sem URLs, credenciais ou texto recebido da rede. */
object RequestMessage {
    fun forFailure(error: Throwable): String = when {
        error is SSLException -> "Não foi possível verificar a conexão segura com o Core. Confira o certificado."
        error is SocketTimeoutException -> "O Core demorou para responder. Confira a conexão e tente novamente."
        error is CoreClient.Failure && error.status == 403 -> "Sua conta não tem permissão para consultar estes dados."
        error is CoreClient.Failure && error.status == 429 -> "Muitas tentativas. Aguarde antes de tentar novamente."
        error is CoreClient.Failure && error.status in 500..599 -> "O Core não conseguiu atender agora. Tente novamente mais tarde."
        error is IOException -> "Não foi possível conectar ao Core. Confira a rede e tente novamente."
        else -> "Não foi possível concluir a operação. Tente novamente."
    }
}
