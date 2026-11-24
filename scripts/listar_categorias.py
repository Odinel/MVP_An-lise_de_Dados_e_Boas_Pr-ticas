"""Gera o recorte dos indicadores de continuidade (DEC/FEC) usado no MVP.

O arquivo completo da ANEEL (cerca de 1 GB) é grande demais para o GitHub.
Este script lê esse arquivo em blocos e mantém só as distribuidoras, os anos
e os indicadores do estudo, salvando o recorte em data/raw/.

Os valores são mantidos como texto, exatamente como vieram da ANEEL (inclusive
espaços e vírgula decimal): a limpeza e a conversão de tipos são decisões
documentadas no notebook, não aqui.

Uso (na raiz do repositório):
    python scripts/recorte_aneel.py
"""

from pathlib import Path

import pandas as pd

# --- Configuração: ajuste com a saída de scripts/listar_categorias.py --------
ARQUIVO_ORIGEM = Path("data/download/dec_fec.csv")
ARQUIVO_SAIDA = Path("data/raw/dec_fec_energisa_2020_2025.csv")

DISTRIBUIDORAS = {"EAC", "EMS", "EMT", "EPB", "ERO", "ESE", "ESS", "ETO", "EMR"}
ANO_INICIAL = 2020
ANO_FINAL = 2025
INDICADORES: set[str] | None = None  # None mantém todos os indicadores

LINHAS_POR_BLOCO = 500_000
# -----------------------------------------------------------------------------


def filtrar_bloco(bloco: pd.DataFrame) -> pd.DataFrame:
    """Mantém as linhas das distribuidoras, anos e indicadores escolhidos."""
    agente = bloco["SigAgente"].str.strip()
    manter = agente.isin(DISTRIBUIDORAS)

    ano = pd.to_numeric(bloco["AnoIndice"], errors="coerce")
    manter &= ano.between(ANO_INICIAL, ANO_FINAL)

    if INDICADORES is not None:
        manter &= bloco["SigIndicador"].str.strip().isin(INDICADORES)

    return bloco[manter]


def main() -> None:
    linhas_lidas = 0
    partes = []

    leitor = pd.read_csv(
        ARQUIVO_ORIGEM,
        sep=";",
        encoding="utf-8",
        dtype=str,
        chunksize=LINHAS_POR_BLOCO,
    )
    for bloco in leitor:
        linhas_lidas += len(bloco)
        partes.append(filtrar_bloco(bloco))

    recorte = pd.concat(partes, ignore_index=True)

    ARQUIVO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    recorte.to_csv(ARQUIVO_SAIDA, sep=";", index=False, encoding="utf-8")

    tamanho_mb = ARQUIVO_SAIDA.stat().st_size / 1_000_000
    encontradas = set(recorte["SigAgente"].str.strip().unique())
    print(f"Linhas lidas no arquivo completo: {linhas_lidas:,}")
    print(f"Linhas no recorte: {len(recorte):,}")
    print(f"Distribuidoras encontradas: {sorted(encontradas)}")
    faltando = DISTRIBUIDORAS - encontradas
    if faltando:
        print(f"Atenção: siglas sem nenhuma linha: {sorted(faltando)}")
    print(f"Arquivo salvo: {ARQUIVO_SAIDA} ({tamanho_mb:.1f} MB)")
    if tamanho_mb >= 100:
        print("Atenção: o GitHub recusa arquivos acima de 100 MB. Reduza o recorte.")


if __name__ == "__main__":
    main()