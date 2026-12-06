let
    // Intervalo completo do ano para compatibilidade com Inteligência Temporal (DAX)
    DataInicial = #date(2025, 1, 1),
    DataFinal = #date(2025, 12, 31),
    QuantidadeDias = Duration.Days(DataFinal - DataInicial) + 1,

    // Gera lista contínua de datas
    ListaDatas = List.Dates(DataInicial, QuantidadeDias, #duration(1, 0, 0, 0)),
    TabelaBase = Table.FromList(ListaDatas, Splitter.SplitByNothing(), {"Data"}, null, ExtraValues.Error),
    DataTipada = Table.TransformColumnTypes(TabelaBase, {{"Data", type date}}),

    // Atributos de calendário em pt-BR + chave numérica de ordenação
    ComAno = Table.AddColumn(DataTipada, "Ano", each Date.Year([Data]), Int64.Type),
    ComMesNum = Table.AddColumn(ComAno, "MesNum", each Date.Month([Data]), Int64.Type),
    ComMesNome = Table.AddColumn(ComMesNum, "MesNome", each Text.Proper(Date.MonthName([Data], "pt-BR")), type text),
    ComMesAbrev = Table.AddColumn(ComMesNome, "MesAbrev", each Text.Start([MesNome], 3), type text),
    ComMesAno = Table.AddColumn(ComMesAbrev, "MesAno", each [MesAbrev] & "/" & Text.From([Ano]), type text),
    ComAnoMesOrdem = Table.AddColumn(ComMesAno, "AnoMesOrdem", each [Ano] * 100 + [MesNum], Int64.Type),
    ComTrimestre = Table.AddColumn(ComAnoMesOrdem, "Trimestre", each "T" & Text.From(Date.QuarterOfYear([Data])), type text)
in
    ComTrimestre