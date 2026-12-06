"""Auditoria e reconciliação independente do pipeline ETL da Rabbitech.

Reproduz exatamente as regras implementadas no Power Query (src/powerquery/fVendas.m)
e imprime todos os KPIs esperados para conferência cruzada com o Power BI.
"""

import csv
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

CAMINHO_BASE_BRUTA = Path("data/raw/vendas_brutas.csv")

REGIOES_OFICIAIS = {
    "norte": "Norte",
    "nordeste": "Nordeste",
    "sudeste": "Sudeste",
    "sul": "Sul",
    "centro oeste": "Centro-Oeste",
    "centro-oeste": "Centro-Oeste",
}


def parse_data(texto: str) -> datetime:
    """Converte datas nos 3 formatos da base bruta sem risco de inversão dia/mês."""
    texto = texto.strip()
    if len(texto) == 10 and texto[4] == "-":
        return datetime.strptime(texto, "%Y-%m-%d")
    if "/" in texto:
        return datetime.strptime(texto, "%d/%m/%Y")
    if "-" in texto:
        return datetime.strptime(texto, "%d-%m-%Y")
    raise ValueError(f"Formato de data não suportado: {texto}")


def padronizar_regiao(texto: str) -> str:
    """Normaliza grafias e capitalizações para as 5 regiões oficiais (fail-fast)."""
    chave = texto.strip().lower()
    if chave not in REGIOES_OFICIAIS:
        raise ValueError(f"Região não mapeada: {texto}")
    return REGIOES_OFICIAIS[chave]


def executar_auditoria(caminho_csv: Path) -> None:
    with caminho_csv.open(mode="r", encoding="utf-8", newline="") as arquivo:
        linhas_brutas = list(csv.DictReader(arquivo))

    padronizadas = []
    for linha in linhas_brutas:
        valor_txt = linha["valor"].strip()
        vendedor_txt = linha["vendedor"].strip()
        padronizadas.append((
            parse_data(linha["data"]),
            padronizar_regiao(linha["regiao"]),
            linha["produto"].strip(),
            int(linha["quantidade"].strip()),
            Decimal(valor_txt) if valor_txt else None,
            vendedor_txt if vendedor_txt else None,
        ))

    # Deduplicação preservando a primeira ocorrência (equivalente ao Table.Distinct)
    vistos = set()
    sem_duplicatas = []
    for registro in padronizadas:
        if registro not in vistos:
            vistos.add(registro)
            sem_duplicatas.append(registro)

    # Tratamento de nulos: vendedor -> "Não informado"; valor nulo -> removido
    finais = []
    nulos_vendedor = 0
    nulos_valor = 0
    for data, regiao, produto, qtd, valor, vendedor in sem_duplicatas:
        if vendedor is None:
            vendedor = "Não informado"
            nulos_vendedor += 1
        if valor is None:
            nulos_valor += 1
            continue
        finais.append({
            "Data": data,
            "Regiao": regiao,
            "Produto": produto,
            "Quantidade": qtd,
            "Valor": valor,
            "Vendedor": vendedor,
        })

    receita_total = sum(r["Valor"] for r in finais)
    qtd_vendas = len(finais)
    qtd_unidades = sum(r["Quantidade"] for r in finais)
    ticket_medio = receita_total / qtd_vendas

    print("=== RESUMO DO PIPELINE ETL ===")
    print(f"Linhas brutas:            {len(linhas_brutas)}")
    print(f"Duplicatas removidas:     {len(linhas_brutas) - len(sem_duplicatas)}")
    print(f"Vendedor nulo imputado:   {nulos_vendedor}")
    print(f"Valor nulo removido:      {nulos_valor}")
    print(f"Linhas finais (fVendas):  {qtd_vendas}")

    print("\n=== KPIs GERAIS (CONFERÊNCIA POWER BI) ===")
    print(f"Receita Total:  R$ {receita_total:,.2f}")
    print(f"Qtd Vendas:     {qtd_vendas}")
    print(f"Qtd Unidades:   {qtd_unidades}")
    print(f"Ticket Médio:   R$ {ticket_medio:,.2f}")

    for titulo, campo in [
        ("RECEITA POR REGIÃO", "Regiao"),
        ("RECEITA POR PRODUTO", "Produto"),
        ("RECEITA POR VENDEDOR", "Vendedor"),
    ]:
        totais = defaultdict(Decimal)
        for r in finais:
            totais[r[campo]] += r["Valor"]
        print(f"\n=== {titulo} ===")
        for chave, val in sorted(totais.items(), key=lambda x: x[1], reverse=True):
            share = (val / receita_total) * 100
            print(f"{chave:<18} R$ {val:>10,.2f}  ({share:5.2f}%)")

    mensal = defaultdict(Decimal)
    for r in finais:
        mensal[r["Data"].strftime("%Y-%m")] += r["Valor"]
    print("\n=== EVOLUÇÃO MENSAL ===")
    anterior = None
    for mes in sorted(mensal):
        atual = mensal[mes]
        mom = f"{((atual - anterior) / anterior * 100):+6.2f}%" if anterior else "    N/A"
        print(f"{mes}   R$ {atual:>10,.2f}   MoM: {mom}")
        anterior = atual


if __name__ == "__main__":
    executar_auditoria(CAMINHO_BASE_BRUTA)