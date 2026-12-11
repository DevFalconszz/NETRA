package dev.netra.mobile

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class PageWindowTest {
    private fun response(offset: Int, total: Int, count: Int, limit: Int = 50): JSONObject {
        val data = JSONArray()
        repeat(count) { data.put(JSONObject()) }
        return JSONObject().put("data", data).put("pagination",
            JSONObject().put("offset", offset).put("total", total).put("limit", limit))
    }

    @Test fun navigationHandlesFirstMiddleLastAndBeyond() {
        val first = PageWindow.from(response(0, 120, 50), 0)
        assertFalse(first.hasPrevious)
        assertTrue(first.hasNext)
        assertEquals(50, first.nextOffset)
        val middle = PageWindow.from(response(50, 120, 50), 50)
        assertEquals(0, middle.previousOffset)
        assertEquals(100, middle.nextOffset)
        val last = PageWindow.from(response(100, 120, 20), 100)
        assertTrue(last.hasPrevious)
        assertFalse(last.hasNext)
        val beyond = PageWindow.from(response(150, 120, 0), 150)
        assertTrue(beyond.hasPrevious)
        assertFalse(beyond.hasNext)
    }

    @Test fun rejectsInconsistentResponses() {
        assertThrows(IllegalArgumentException::class.java) { PageWindow.from(response(0, 10, 1), 50) }
        assertThrows(IllegalArgumentException::class.java) { PageWindow.from(response(0, 10, 11), 0) }
        assertThrows(IllegalArgumentException::class.java) { PageWindow.from(response(0, 100, 1), 0) }
        assertThrows(IllegalArgumentException::class.java) { PageWindow.from(response(0, 10, 0), 0) }
        assertThrows(IllegalArgumentException::class.java) { PageWindow.from(response(0, 0, 0, 0), 0) }
    }
}
