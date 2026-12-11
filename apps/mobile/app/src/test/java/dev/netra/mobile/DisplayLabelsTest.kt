package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Test

class DisplayLabelsTest {
    @Test fun labelsKnownValuesAndDoesNotInferUnknownHealth() {
        assertEquals("Saudável", DisplayLabels.assetStatus("healthy"))
        assertEquals("Degradado", DisplayLabels.assetStatus("degraded"))
        assertEquals("Fora do ar", DisplayLabels.assetStatus("down"))
        assertEquals("Desconhecido", DisplayLabels.assetStatus("unknown"))
        assertEquals("Não reconhecido", DisplayLabels.assetStatus("future_value"))
        assertEquals("Crítica", DisplayLabels.severity("critical"))
        assertEquals("Alta", DisplayLabels.severity("high"))
        assertEquals("Média", DisplayLabels.severity("medium"))
        assertEquals("Baixa", DisplayLabels.severity("low"))
        assertEquals("Não reconhecida", DisplayLabels.severity(""))
        assertEquals("Aberto", DisplayLabels.incidentStatus("open"))
        assertEquals("Reconhecido", DisplayLabels.incidentStatus("acknowledged"))
        assertEquals("Resolvido", DisplayLabels.incidentStatus("resolved"))
        assertEquals("Não reconhecido", DisplayLabels.incidentStatus("future_value"))
    }
}
