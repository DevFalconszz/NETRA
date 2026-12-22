package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LiveRefreshTest {
    @Test fun optionsCycleAndUnknownValuesFallBackToTheDefault() {
        assertEquals(30, LiveRefresh.next(20)); assertEquals(60, LiveRefresh.next(30)); assertEquals(0, LiveRefresh.next(60)); assertEquals(20, LiveRefresh.next(0))
        assertEquals(LiveRefresh.DEFAULT, LiveRefresh.normalize(7)); assertEquals(LiveRefresh.DEFAULT, LiveRefresh.normalize(-1))
        assertEquals(30, LiveRefresh.next(999))          // valor corrompido nas preferências vira o padrão e avança
        assertTrue(LiveRefresh.OPTIONS.all { it == 0 || it >= 20 })   // nunca abaixo do cache do Core
    }

    @Test fun labelsAreReadable() {
        assertEquals("Ao vivo: desligado", LiveRefresh.label(0)); assertEquals("Ao vivo: a cada 30 s", LiveRefresh.label(30))
        assertEquals("Ao vivo: a cada 20 s", LiveRefresh.label(5))
    }

    @Test fun failuresBackOffExponentiallyAndAreCapped() {
        assertEquals(20_000L, LiveRefresh.delayMs(20, 0)); assertEquals(40_000L, LiveRefresh.delayMs(20, 1)); assertEquals(80_000L, LiveRefresh.delayMs(20, 2))
        assertEquals(300_000L, LiveRefresh.delayMs(60, 4)); assertEquals(300_000L, LiveRefresh.delayMs(60, 99))   // teto de 5 min
        assertEquals(20_000L, LiveRefresh.delayMs(20, -3)); assertEquals(0L, LiveRefresh.delayMs(0, 2))
    }

    @Test fun dueOnlyWhenEnabledAndEnoughTimePassed() {
        assertFalse(LiveRefresh.due(0, 0, 0, 1_000_000)); assertFalse(LiveRefresh.due(20, 0, 100_000, 110_000))
        assertTrue(LiveRefresh.due(20, 0, 100_000, 120_000)); assertFalse(LiveRefresh.due(20, 2, 100_000, 150_000)); assertTrue(LiveRefresh.due(20, 2, 100_000, 180_000))
    }

    @Test fun ageText() {
        assertEquals("agora", LiveRefresh.age(1_000)); assertEquals("há 12 s", LiveRefresh.age(12_500)); assertEquals("há 3 min", LiveRefresh.age(185_000)); assertEquals("há 2 h", LiveRefresh.age(7_300_000))
    }
}
