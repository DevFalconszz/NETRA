package dev.netra.mobile

import org.json.JSONObject

/** Estado de paginação limitado ao contrato; não estima itens ausentes. */
data class PageWindow(val offset: Int, val size: Int, val total: Int, val limit: Int) {
    val hasPrevious: Boolean get() = offset > 0
    val hasNext: Boolean get() = size > 0 && offset.toLong() + size < total && offset.toLong() + limit <= Int.MAX_VALUE
    val previousOffset: Int get() = (offset - limit).coerceAtLeast(0)
    val nextOffset: Int get() = if (hasNext) offset + limit else offset

    companion object {
        fun from(response: JSONObject, expectedOffset: Int): PageWindow {
            val pagination = response.getJSONObject("pagination")
            val offset = pagination.getInt("offset")
            val total = pagination.getInt("total")
            val limit = pagination.getInt("limit")
            val size = response.getJSONArray("data").length()
            require(offset == expectedOffset && offset >= 0 && total >= 0 && limit in 1..200 && size <= limit &&
                (size != 0 || offset >= total) && (size == 0 || offset.toLong() + size <= total) &&
                (size == 0 || size == limit || offset.toLong() + size == total.toLong())) { "Paginação inválida." }
            return PageWindow(offset, size, total, limit)
        }
    }
}
