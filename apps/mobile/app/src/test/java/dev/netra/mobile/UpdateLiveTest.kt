package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File

/** Opt-in (NETRA_TEST_LIVE_GITHUB=1): exercita o código de rede contra o GitHub oficial, somente leitura. */
class UpdateLiveTest {
    @Test fun findsDownloadsAndVerifiesTheRealRelease() {
        assumeTrue(System.getenv("NETRA_TEST_LIVE_GITHUB") == "1")
        val release = UpdateChecker(GithubHttp::get).latest("0.1.0-experimental")
        assertNotNull(release)
        assertTrue(release!!.apkName.startsWith("NETRA-") && release.apkName.endsWith(".apk"))
        assertNull(UpdateChecker(GithubHttp::get).latest("99.0.0-experimental"))        // nunca oferece versão mais antiga
        val folder = File(System.getProperty("java.io.tmpdir"), "netra-live-update").apply { deleteRecursively() }
        var last = 0
        val apk = UpdateDownloader.fetch(release, folder) { last = it }                  // baixa, confere tamanho e SHA-256
        assertEquals(release.apkSize, apk.length()); assertEquals(100, last)
        folder.deleteRecursively()
    }
}
