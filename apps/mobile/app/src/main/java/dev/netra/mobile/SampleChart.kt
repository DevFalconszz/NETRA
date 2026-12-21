package dev.netra.mobile

/** Distribuições da amostra recebida, não de todos os registros ou de uma série temporal. */
data class ChartRow(val label: String, val count: Int)

data class SampleChart(val title: String, val sampleSize: Int, val total: Int, val rows: List<ChartRow>) {
    init {
        require(sampleSize >= 0 && total >= sampleSize)
        require(rows.all { it.count >= 0 } && rows.sumOf { it.count.toLong() } == sampleSize.toLong())
    }

    companion object {
        fun assets(data: Dashboard) = SampleChart("Estado dos ativos", data.sampled, data.assetTotal, listOf(
            ChartRow("Saudáveis", data.healthy), ChartRow("Degradados", data.degraded),
            ChartRow("Fora do ar", data.down), ChartRow("Desconhecidos", data.unknown),
            ChartRow("Não reconhecidos", data.unrecognized),
        ))

        fun incidents(data: Dashboard) = SampleChart("Severidade dos incidentes abertos", data.incidentSampled, data.openIncidents, listOf(
            ChartRow("Críticos", data.critical), ChartRow("Altos", data.high),
            ChartRow("Médios", data.medium), ChartRow("Baixos", data.low),
            ChartRow("Não reconhecidos", data.unknownSeverity),
        ))
    }
}
