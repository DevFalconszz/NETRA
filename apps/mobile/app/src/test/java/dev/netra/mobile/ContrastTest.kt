package dev.netra.mobile

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Pares de cor realmente usados em layouts, estilos e MainActivity (texto normal exige 4,5:1). */
class ContrastTest {
    private val pairs = listOf(
        Triple("#FF6B86", "#071410", "perigo no início do painel"),
        Triple("#FFD166", "#071410", "alerta no início do painel"),
        Triple("#8FAAA0", "#071410", "desconhecido no início do painel"),
        Triple("#EFFAF4", "#0E3A2B", "título do banner"),
        Triple("#B5CFC1", "#0E3A2B", "subtítulo do banner"),
        Triple("#5CFFC0", "#1A6B50", "navegação selecionada (início do gradiente)"),
        Triple("#33E9A6", "#06241A", "destaque sobre o fundo"),
        Triple("#9FB9AE", "#06241A", "texto discreto sobre o fundo"),
        Triple("#71DDB3", "#030B09", "marca"),
        Triple("#FF6B86", "#0B241B", "perigo no painel"),
        Triple("#FFD166", "#0B241B", "alerta no painel"),
        Triple("#8FAAA0", "#0B241B", "desconhecido e planejado no painel"),
        Triple("#33E9A6", "#0B241B", "saudável e destaque no painel"),
        Triple("#B5CFC1", "#12261F", "texto secundário sobre trilha"),
        Triple("#5CFFC0", "#124534", "chip selecionado"),
        Triple("#D4E9DE", "#0A1B16", "chip"),
        Triple("#F2FFF9", "#030B09", "marca no fundo"),
        Triple("#71DDB3", "#030B09", "subtítulo no fundo"),
        Triple("#9FB9AE", "#030B09", "aviso experimental no fundo"),
        Triple("#FFD28D", "#030B09", "aviso no fundo"),
        Triple("#D9EDE2", "#030B09", "status no fundo"),
        Triple("#33E9A6", "#0B241B", "rótulo no painel"),
        Triple("#EFFAF4", "#0B241B", "texto no painel"),
        Triple("#B5CFC1", "#0B241B", "texto secundário no painel"),
        Triple("#5CFFC0", "#124534", "navegação selecionada"),
        Triple("#D4E9DE", "#071713", "navegação"),
        Triple("#EFFAF4", "#07110E", "texto principal no fundo"),
        Triple("#EFFAF4", "#101F1B", "texto em painel"),
        Triple("#EFFAF4", "#091410", "texto em campo"),
        Triple("#D9EDE2", "#07110E", "status"),
        Triple("#B5CFC1", "#101F1B", "texto secundário em painel"),
        Triple("#A8BDB5", "#091410", "dica de campo"),
        Triple("#A8C7B8", "#07110E", "subtítulo"),
        Triple("#63E0A3", "#101F1B", "rótulo de cartão"),
        Triple("#45E0A1", "#07110E", "destaque no fundo"),
        Triple("#FFD28D", "#07110E", "aviso"),
        Triple("#061710", "#45E0A1", "botão primário"),
        Triple("#061710", "#78F2BD", "botão primário pressionado"),
        Triple("#EFFAF4", "#1B332A", "botão secundário"),
        Triple("#EFFAF4", "#35594B", "botão secundário pressionado"),
    )

    @Test fun textPairsMeetWcagAa() {
        val failures = pairs.filter { Contrast.ratio(it.first, it.second) < 4.5 }
            .map { "${it.third}: %.2f".format(Contrast.ratio(it.first, it.second)) }
        assertTrue("Contraste abaixo de 4,5:1 — $failures", failures.isEmpty())
    }

    @Test fun knownRatios() {
        assertEquals(21.0, Contrast.ratio("#FFFFFF", "#000000"), 0.01)
        assertEquals(1.0, Contrast.ratio("#123456", "#123456"), 0.001)
    }
}
