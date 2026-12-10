from pathlib import Path
from datetime import datetime, timezone
import csv
import json
import pandas as pd
from .bronze import sha256, salvar_json, ANOS

ROOT = Path(__file__).resolve().parents[1]
BRONZE_DIR = ROOT / 'data' / 'bronze'
SILVER_DIR = ROOT / 'data' / 'silver'
CHUNK_SIZE = 100_000
UFS = set('AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split())
COLUNAS = ['SG_UF_NOT', 'DT_NOTIFIC']


def detectar_separador(caminho):
    with caminho.open(encoding='latin1', newline='') as f:
        cabecalho = f.readline()
    return csv.Sniffer().sniff(cabecalho, delimiters=';,\t|').delimiter


def executar_silver():
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    meta = SILVER_DIR / 'metadados_silver.json'
    meta.unlink(missing_ok=True)
    bronze_meta = BRONZE_DIR / 'metadados_coleta.json'
    bronze = json.loads(bronze_meta.read_text(encoding='utf-8'))
    arquivos = bronze['arquivos']
    if not bronze['completo'] or sorted(i['ano'] for i in arquivos if i['status'] == 'baixado') != list(ANOS):
        raise ValueError('Bronze incompleta.')
    relatorio = []
    for item in arquivos:
        origem = BRONZE_DIR / item['arquivo']
        if sha256(origem) != item['sha256']:
            raise ValueError(f'Arquivo Bronze alterado: {origem.name}')
        destino = SILVER_DIR / f'{origem.stem}_silver.csv'
        temp = destino.with_suffix('.csv.part')
        sep = detectar_separador(origem)
        # Os CSVs do SUS são lidos como texto para preservar códigos.
        with origem.open(encoding='latin1', newline='') as f:
            nomes = next(csv.reader(f, delimiter=sep))
        mapa = {n.strip().upper(): n for n in nomes}
        if len(mapa) != len(nomes) or not set(COLUNAS).issubset(mapa):
            raise ValueError(f'Colunas obrigatórias ausentes ou duplicadas: {origem.name}')
        total = faltantes_uf = datas_invalidas = datas_ausentes = ufs_invalidas = 0
        primeiro = True
        try:
            for parte in pd.read_csv(origem, sep=sep, encoding='latin1', dtype='string',
                                     usecols=[mapa[c] for c in COLUNAS], chunksize=CHUNK_SIZE):
                parte.columns = parte.columns.str.strip().str.upper()
                uf = parte['SG_UF_NOT'].str.strip().str.upper().replace(['', 'NA', 'N/A', 'NULL', 'NÃO INFORMADO'], pd.NA)
                faltantes_uf += int(uf.isna().sum())
                ufs_invalidas += int((uf.notna() & ~uf.isin(UFS)).sum())
                parte['SG_UF_NOT'] = uf.where(uf.isin(UFS), pd.NA)
                datas = parte['DT_NOTIFIC'].str.strip().replace(['', 'NA', 'N/A', 'NULL', 'null', 'Não informado'], pd.NA)
                convertidas = pd.to_datetime(datas, format='%d/%m/%Y', errors='coerce')
                datas_ausentes += int(datas.isna().sum())
                datas_invalidas += int((datas.notna() & convertidas.isna()).sum())
                parte['DT_NOTIFIC'] = convertidas.dt.strftime('%Y-%m-%d')
                parte['ANO_ARQUIVO'] = item['ano']
                parte = parte[['ANO_ARQUIVO', 'SG_UF_NOT', 'DT_NOTIFIC']]
                total += len(parte)
                parte.to_csv(temp, mode='w' if primeiro else 'a', header=primeiro,
                             index=False, encoding='utf-8')
                primeiro = False
            if total == 0:
                raise ValueError(f'Arquivo sem registros: {origem.name}')
            temp.replace(destino)
        finally:
            temp.unlink(missing_ok=True)
        relatorio.append({'ano': item['ano'], 'origem': origem.name, 'arquivo': destino.name,
                          'sha256': sha256(destino), 'linhas_lidas': total, 'linhas_gravadas': total,
                          'uf_ausente': faltantes_uf, 'uf_invalida': ufs_invalidas,
                          'data_ausente': datas_ausentes, 'data_invalida': datas_invalidas,
                          'separador': sep, 'encoding_origem': 'latin1'})
        print(f'{item["ano"]}: {total:,} registros tratados.')
    salvar_json(meta, {'completo': True, 'gerado_em': datetime.now(timezone.utc).isoformat(),
        'bronze_manifest_sha256': sha256(bronze_meta), 'decisoes': [
            'Selecionar somente as colunas necessárias; demais campos permanecem na Bronze.',
            'Padronizar UF de notificação; UF ausente ou inválida permanece nula.',
            'Converter datas de notificação DD/MM/AAAA para ISO AAAA-MM-DD; inválidas ficam nulas.',
            'ANO_ARQUIVO inteiro representa o ano da base, não necessariamente da notificação.',
            'Não excluir linhas, imputar valores nem deduplicar sem critério documentado.',
            'Gravar CSV UTF-8; tipos são reaplicados na leitura quando necessários.'
        ], 'arquivos': relatorio})
    print('Silver validada.')


if __name__ == '__main__':
    executar_silver()
