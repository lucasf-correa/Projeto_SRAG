
from pathlib import Path
import csv
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BRONZE_DIR = ROOT / "data" / "bronze"
SILVER_DIR = ROOT / "data" / "silver"
CHUNK_SIZE = 100_000

def detectar_separador(caminho):
    """Tenta identificar se o CSV usa vírgula, ponto e vírgula ou tabulação."""
    with open(caminho, "r", encoding="latin1", newline="") as arquivo:
        amostra = arquivo.read(20000)
    try:
        return csv.Sniffer().sniff(amostra, delimiters=";,\t|").delimiter
    except csv.Error:
        return ";"

def limpar_colunas(df):
    df.columns = [str(coluna).strip().upper() for coluna in df.columns]
    # Normaliza marcadores comuns de ausência, sem excluir registros.
    df = df.replace(
        ["", " ", "NA", "N/A", "NULL", "null", "Não informado"],
        pd.NA
    )
    return df

def executar_silver():
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    arquivos = sorted(BRONZE_DIR.glob("*.csv"))

    if not arquivos:
        raise FileNotFoundError("Nenhum CSV encontrado em data/bronze. Execute Bronze primeiro.")

    for origem in arquivos:
        destino = SILVER_DIR / f"{origem.stem}_silver.csv"
        separador = detectar_separador(origem)
        primeiro = True
        total = 0

        print(f"Preparando {origem.name}...")
        leitor = pd.read_csv(
            origem,
            sep=separador,
            encoding="latin1",
            dtype=str,
            chunksize=CHUNK_SIZE,
            low_memory=False
        )

        for parte in leitor:
            parte = limpar_colunas(parte)
            parte.to_csv(
                destino,
                index=False,
                mode="w" if primeiro else "a",
                header=primeiro,
                encoding="utf-8-sig"
            )
            total += len(parte)
            primeiro = False

        print(f"  {total:,} registros gravados em {destino.name}")

    print("Silver finalizada. Os dados foram padronizados sem excluir linhas.")

if __name__ == "__main__":
    executar_silver()
