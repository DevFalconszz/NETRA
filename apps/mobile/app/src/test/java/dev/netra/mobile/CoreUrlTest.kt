package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class CoreUrlTest {
    @Test fun acceptsHttpsWithExactApiPrefix() {
        assertEquals("https://core.example.com:8443/api/v1", CoreUrl.validate(" https://core.example.com:8443/api/v1/ "))
    }

    @Test fun rejectsUnsafeOrAmbiguousUrls() {
        listOf("http://localhost/api/v1", "https://user:password@example.com/api/v1",
            "https://example.com/api/v1?token=x", "https://example.com/api/v1#x",
            "https://example.com/", "https://example.com/api/v1/extra", "https:///api/v1",
            "https://example.com:0/api/v1", "https://example.com/api%2fv1").forEach { url ->
            assertThrows(IllegalArgumentException::class.java) { CoreUrl.validate(url) }
        }
    }
}
