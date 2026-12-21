package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class ListSelectionTest {
    @Test fun searchAndPageCreateCandidatesWithoutChangingConfirmedSelection() {
        val confirmed = ListSelection(50, "switch")
        assertEquals(ListSelection(100, "switch"), confirmed.page(100))
        assertEquals(ListSelection(0, "roteador"), confirmed.search("  roteador  "))
        assertEquals(ListSelection(50, "switch"), confirmed)
    }

    @Test fun rejectsInvalidPageAndFilter() {
        assertThrows(IllegalArgumentException::class.java) { ListSelection(-1) }
        assertThrows(IllegalArgumentException::class.java) { ListSelection(query = "x".repeat(121)) }
    }
}
