package dev.netra.mobile

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.ZoneId

class HeadlineTest {
    private fun dash(vararg status: String): Dashboard {
        val data = status.joinToString(",") { """{"status":"$it"}""" }
        return Dashboard.from(true, JSONObject("""{"data":[$data],"pagination":{"total":${status.size}}}"""),
            JSONObject("""{"data":[],"pagination":{"total":0}}"""))
    }

    @Test fun emptyIsUnknownNeverHealthy() = assertEquals(Level.UNKNOWN, Headline.from(dash()).level)
    @Test fun downWinsOverDegraded() = assertEquals(Level.DANGER, Headline.from(dash("healthy", "degraded", "down")).level)
    @Test fun degradedIsWarning() {
        val h = Headline.from(dash("healthy", "degraded", "degraded"))
        assertEquals(Level.WARN, h.level); assertEquals("2 degradados", h.title)
    }
    @Test fun allHealthyDoesNotClaimWholeNetwork() {
        val h = Headline.from(dash("healthy", "healthy"))
        assertEquals(Level.OK, h.level)
        assertEquals("Não comprova a saúde da rede inteira.", h.detail)
    }
    @Test fun unknownMixIsIncomplete() = assertEquals(Level.UNKNOWN, Headline.from(dash("healthy", "unknown")).level)

    @Test fun timeLabelUsesZoneAndRejectsGarbage() {
        assertEquals("01/01 09:30", TimeLabel.short("2026-01-01T12:30:00Z", ZoneId.of("America/Sao_Paulo")))
        assertEquals("", TimeLabel.short("ontem"))
    }
}
