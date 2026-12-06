let
    Fonte = Csv.Document(File.Contents("C:\Users\Igor Pedrol\rabbitech\rabbitech-api\data\vendas_brutas.csv"),[Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    CabeçalhosPromovidos = Table.PromoteHeaders(Fonte, [PromoteAllScalars=true]),
    VaziosParaNull = Table.ReplaceValue(CabeçalhosPromovidos,"",null,Replacer.ReplaceValue,{"data", "regiao", "produto", "quantidade", "valor", "vendedor"}),
    TextosAparados = Table.TransformColumns(VaziosParaNull,{{"data", Text.Trim, type text}, {"regiao", Text.Trim, type text}, {"produto", Text.Trim, type text}, {"quantidade", Text.Trim, type text}, {"valor", Text.Trim, type text}, {"vendedor", Text.Trim, type text}}),
    RegiaoCapitalizada = Table.TransformColumns(TextosAparados,{{"regiao", Text.Proper, type text}}),
    RegiaoPadronizada = Table.ReplaceValue(RegiaoCapitalizada,"Centro Oeste","Centro-Oeste",Replacer.ReplaceText,{"regiao"}),
    DataPadronizada = Table.TransformColumnTypes(RegiaoPadronizada, {{"data", type date}}, "pt-BR"),
    QuantidadeTipada = Table.TransformColumnTypes(DataPadronizada,{{"quantidade", Int64.Type}}),
    ValorTipado = Table.TransformColumnTypes(QuantidadeTipada, {{"valor", Currency.Type}}, "en-US"),
    DuplicatasRemovidas = Table.Distinct(ValorTipado),
    VendedorNuloTratado = Table.ReplaceValue(DuplicatasRemovidas,null,"Não informado",Replacer.ReplaceValue,{"vendedor"}),
    ValorNuloRemovido = Table.SelectRows(VendedorNuloTratado, each ([valor] <> null)),
    ColunasRenomeadas = Table.RenameColumns(ValorNuloRemovido,{{"data", "Data"}, {"regiao", "Regiao"}, {"produto", "Produto"}, {"quantidade", "Quantidade"}, {"valor", "Valor"}, {"vendedor", "Vendedor"}})
in
    ColunasRenomeadas