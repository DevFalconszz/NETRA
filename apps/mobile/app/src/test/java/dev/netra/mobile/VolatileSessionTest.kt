package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.IOException
import java.util.concurrent.Callable
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class VolatileSessionTest {
    private fun tokens(access: String, refresh: String) = SessionTokens(access, refresh)

    @Test fun refreshesOnceOn401AndUsesRotatedPair() {
        val used = mutableListOf<String>()
        val session = VolatileSession(tokens("old_access", "old_refresh"),
            { used.add(it); tokens("new_access", "new_refresh") }, {})
        val result = session.read { token ->
            if (token == "old_access") throw CoreClient.Failure(401)
            token
        }
        assertEquals("new_access", result)
        assertEquals(listOf("old_refresh"), used)
        assertEquals("new_access", session.read { it })
        assertFalse(tokens("secret_access", "secret_refresh").toString().contains("secret"))
    }

    @Test fun ambiguousRefreshFailureEndsSessionWithoutRetry() {
        var refreshCalls = 0
        val session = VolatileSession(tokens("old_access", "old_refresh"), {
            refreshCalls++
            throw IOException("resposta perdida")
        }, {})
        assertThrows(SessionExpired::class.java) { session.read { throw CoreClient.Failure(401) } }
        assertThrows(SessionExpired::class.java) { session.read { "not called" } }
        assertEquals(1, refreshCalls)
    }

    @Test fun secondUnauthorizedDoesNotRotateAgain() {
        var refreshCalls = 0
        val session = VolatileSession(tokens("old", "refresh"), {
            refreshCalls++
            tokens("new", "new_refresh")
        }, {})
        assertThrows(SessionExpired::class.java) { session.read { throw CoreClient.Failure(401) } }
        assertThrows(SessionExpired::class.java) { session.read { it } }
        assertEquals(1, refreshCalls)
    }

    @Test fun unchangedRefreshResponseIsRejected() {
        val session = VolatileSession(tokens("old", "refresh"), { tokens("new", "refresh") }, {})
        assertThrows(SessionExpired::class.java) { session.read { throw CoreClient.Failure(401) } }
        assertThrows(SessionExpired::class.java) { session.read { it } }
    }

    @Test fun forbiddenDoesNotTriggerRefreshOrDiscardSession() {
        var refreshCalls = 0
        val session = VolatileSession(tokens("old", "refresh"), {
            refreshCalls++
            tokens("new", "new_refresh")
        }, {})
        assertEquals(403, assertThrows(CoreClient.Failure::class.java) {
            session.read { throw CoreClient.Failure(403) }
        }.status)
        assertEquals("old", session.read { it })
        assertEquals(0, refreshCalls)
    }

    @Test fun concurrentReadsSerializeRotation() {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        var refreshCalls = 0
        val session = VolatileSession(tokens("old", "refresh"), {
            refreshCalls++
            entered.countDown()
            check(release.await(3, TimeUnit.SECONDS))
            tokens("new", "new_refresh")
        }, {})
        val executor = Executors.newFixedThreadPool(2)
        try {
            val first = executor.submit(Callable { session.read { if (it == "old") throw CoreClient.Failure(401) else it } })
            check(entered.await(3, TimeUnit.SECONDS))
            val second = executor.submit(Callable { session.read { it } })
            release.countDown()
            assertEquals("new", first.get(3, TimeUnit.SECONDS))
            assertEquals("new", second.get(3, TimeUnit.SECONDS))
            assertEquals(1, refreshCalls)
        } finally {
            release.countDown()
            executor.shutdownNow()
        }
    }

    @Test fun logoutClearsLocallyAndRevokesRotatedAccessIfNeeded() {
        val revoked = mutableListOf<String>()
        val refreshed = mutableListOf<String>()
        val session = VolatileSession(tokens("old", "refresh"), {
            refreshed.add(it)
            tokens("new", "new_refresh")
        }, {
            revoked.add(it)
            if (it == "old") throw CoreClient.Failure(401)
        })
        session.logout()
        assertEquals(listOf("old", "new"), revoked)
        assertEquals(listOf("refresh"), refreshed)
        assertThrows(SessionExpired::class.java) { session.read { it } }
    }

    @Test fun logoutFailureStillClearsLocalSession() {
        val session = VolatileSession(tokens("old", "refresh"), { throw IOException() }, { throw IOException() })
        assertThrows(IOException::class.java) { session.logout() }
        assertThrows(SessionExpired::class.java) { session.read { it } }
    }

    @Test fun onChangeReportsRotationAndLoss() {
        val events = mutableListOf<String?>()
        val session = VolatileSession(tokens("a1", "r1"), { tokens("a2", "r2") }, {}, { events.add(it?.accessToken) })
        session.read { if (it == "a1") throw CoreClient.Failure(401) else it }
        assertEquals(listOf<String?>("a2"), events)
        assertThrows(SessionExpired::class.java) { session.read { throw CoreClient.Failure(401) } }
        assertEquals(listOf<String?>("a2", null), events)
    }

    @Test fun onChangeClearsOnLogoutAndAmbiguousRefresh() {
        val events = mutableListOf<String?>()
        VolatileSession(tokens("a1", "r1"), { throw IOException() }, {}, { events.add(it?.accessToken) }).also {
            assertThrows(SessionExpired::class.java) { it.read { throw CoreClient.Failure(401) } }
        }
        assertEquals(listOf<String?>(null), events)
        val out = mutableListOf<String?>()
        VolatileSession(tokens("a1", "r1"), { tokens("a2", "r2") }, {}, { out.add(it?.accessToken) }).logout()
        assertEquals(listOf<String?>(null), out)
    }
}
