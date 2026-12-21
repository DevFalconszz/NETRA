package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.IOException
import java.net.SocketTimeoutException
import java.net.UnknownHostException
import javax.net.ssl.SSLHandshakeException

class ResponseCacheTest {
    @Test fun returnsLastValueWithItsTimestamp() {
        val cache = ResponseCache()
        cache.put("a", "v1", 100); cache.put("a", "v2", 200)
        assertEquals("v2", cache.get("a", 300)!!.value)
        assertEquals(200L, cache.get("a", 300)!!.savedAt)
        assertNull(cache.get("b", 300))
    }

    @Test fun expiresOldAndFutureEntries() {
        val cache = ResponseCache(maxAgeMillis = 1000)
        cache.put("a", 1, 5000)
        assertNull(cache.get("a", 7000))
        cache.put("b", 1, 5000)
        assertNull(cache.get("b", 4000)) // relógio retrocedeu: não confiar
    }

    @Test fun evictsLeastRecentlyUsedAndClears() {
        val cache = ResponseCache(maxEntries = 2)
        cache.put("a", 1, 0); cache.put("b", 2, 0)
        cache.get("a", 0)
        cache.put("c", 3, 0)
        assertNull(cache.get("b", 0))
        assertEquals(1, cache.get("a", 0)!!.value)
        cache.clear()
        assertNull(cache.get("a", 0))
    }

    @Test fun onlyNetworkLossMayServeStaleData() {
        assertTrue(ResponseCache.mayServeStale(UnknownHostException()))
        assertTrue(ResponseCache.mayServeStale(SocketTimeoutException()))
        assertTrue(ResponseCache.mayServeStale(IOException()))
        assertFalse(ResponseCache.mayServeStale(SSLHandshakeException("identidade")))
        assertFalse(ResponseCache.mayServeStale(PinMismatchException()))
        assertFalse(ResponseCache.mayServeStale(CoreClient.Failure(401)))
        assertFalse(ResponseCache.mayServeStale(CoreClient.Failure(503)))
        assertFalse(ResponseCache.mayServeStale(SessionExpired()))
    }
}
