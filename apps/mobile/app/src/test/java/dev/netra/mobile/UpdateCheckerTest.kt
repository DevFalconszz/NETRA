package dev.netra.mobile

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class UpdateCheckerTest {
    private val repo = UpdatePolicy.REPO

    private fun release(tag: String, apk: String? = "NETRA-${tag.removePrefix("v")}-debug.apk", sums: Boolean = true, draft: Boolean = false,
                        host: String = "https://github.com/$repo/releases/download/$tag/", size: Long = 1_200_000): JSONObject {
        val assets = JSONArray()
        if (apk != null) assets.put(JSONObject().put("name", apk).put("state", "uploaded").put("size", size).put("browser_download_url", host + apk))
        if (sums) assets.put(JSONObject().put("name", "SHA256SUMS.txt").put("state", "uploaded").put("size", 100).put("browser_download_url", host + "SHA256SUMS.txt"))
        return JSONObject().put("tag_name", tag).put("draft", draft).put("body", "notas $tag").put("html_url", "https://github.com/$repo/releases/tag/$tag").put("assets", assets)
    }

    private fun checker(vararg items: JSONObject) = UpdateChecker({ _, _ -> JSONArray(items.toList()).toString().toByteArray() })

    @Test fun versionsAreComparedNumericallyAndOnlyNewerCounts() {
        assertEquals(Triple(0, 2, 1), Versions.parse("v0.2.1-experimental")); assertEquals(Triple(0, 2, 1), Versions.parse("0.2.1-experimental"))
        listOf("", "v1", "latest", "v1.2.3.4", "v1.2.x", "v1.2.3-UPPER", "v1.2.3; x").forEach { assertNull(it, Versions.parse(it)) }
        assertTrue(Versions.isNewer("v0.2.1-experimental", "0.2.0-experimental")); assertTrue(Versions.isNewer("v0.10.0", "0.9.9"))
        assertFalse(Versions.isNewer("v0.2.0-experimental", "0.2.0-experimental")); assertFalse(Versions.isNewer("v0.1.9-experimental", "0.2.0-experimental"))
        assertFalse(Versions.isNewer("lixo", "0.2.0")); assertFalse(Versions.isNewer("v1.0.0", "desconhecida"))
    }

    @Test fun picksTheHighestCompleteReleaseAndNothingElse() {
        val c = checker(release("v0.2.1-experimental"), release("v0.2.3-experimental", sums = false), release("v0.2.4-experimental", apk = null),
            release("v0.2.5-experimental", draft = true), release("latest"), release("v0.2.2-experimental"), release("v0.2.0-experimental"))
        val found = c.latest("0.2.0-experimental")!!
        assertEquals("v0.2.2-experimental", found.tag); assertEquals("0.2.2-experimental", found.version)
        assertEquals("NETRA-0.2.2-experimental-debug.apk", found.apkName); assertEquals(1_200_000L, found.apkSize)
        assertEquals("https://github.com/$repo/releases/tag/v0.2.2-experimental", found.pageUrl)
        assertNull(c.latest("0.2.2-experimental"))                         // já está nela
        assertNull(c.latest("0.9.0-experimental"))                         // nunca rebaixa
        assertNull(checker().latest("0.2.0-experimental"))
    }

    @Test fun rejectsForeignHostsOtherRepositoriesBadSizesAndOddNames() {
        val evil = release("v0.5.0-experimental", host = "https://evil.example/releases/download/v0.5.0-experimental/")
        val other = release("v0.5.0-experimental", host = "https://github.com/outro/repo/releases/download/v0.5.0-experimental/")
        val huge = release("v0.5.0-experimental", size = UpdatePolicy.MAX_APK + 1)
        val zero = release("v0.5.0-experimental", size = 0)
        val shell = release("v0.5.0-experimental", apk = "evil.sh")
        listOf(evil, other, huge, zero, shell).forEach { assertNull(checker(it).latest("0.2.0-experimental")) }
        assertThrows(UpdateException::class.java) { UpdateChecker({ _, _ -> "isto nao e json".toByteArray() }).latest("0.2.0") }
        assertNotNull(checker(release("v0.5.0-experimental")).latest("0.2.0-experimental"))
    }

    @Test fun urlPolicyAllowsOnlyHttpsGithub() {
        listOf("https://api.github.com/repos/x/y/releases", "https://github.com/a/b/releases/download/v1/a.apk",
            "https://release-assets.githubusercontent.com/x", "https://objects.githubusercontent.com/x").forEach { assertTrue(it, UpdatePolicy.allowedUrl(it)) }
        listOf("http://api.github.com/x", "https://evil.example/x", "https://github.com.evil.example/x", "https://u:p@github.com/x",
            "https://notgithubusercontent.com/x", "file:///etc/passwd", "ftp://github.com/x", "", "isto não é url").forEach { assertFalse(it, UpdatePolicy.allowedUrl(it)) }
    }

    @Test fun checksumFileAndFileDigest() {
        val hash = "a".repeat(64)
        assertEquals(hash, UpdatePolicy.parseSums("$hash  NETRA-1.apk\n${"b".repeat(64)} *outro.apk", "NETRA-1.apk"))
        assertEquals("b".repeat(64), UpdatePolicy.parseSums("$hash  NETRA-1.apk\n${"B".repeat(64)} *outro.apk", "outro.apk"))
        listOf("", "lixo", "${"a".repeat(63)}  NETRA-1.apk").forEach { assertNull(UpdatePolicy.parseSums(it, "NETRA-1.apk")) }
        val file = File.createTempFile("netra", ".bin").apply { writeBytes("abc".toByteArray()); deleteOnExit() }
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", UpdatePolicy.sha256(file))
    }
}
