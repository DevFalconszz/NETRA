package dev.netra.mobile

/** Seleção confirmada pela última resposta validada; não armazena dados do Core. */
data class ListSelection(val offset: Int = 0, val query: String = "") {
    init {
        require(offset >= 0 && query.length <= 120) { "Filtro ou página inválidos." }
    }

    fun page(offset: Int) = ListSelection(offset, query)
    fun search(query: String) = ListSelection(0, query.trim())
}
