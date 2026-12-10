from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import requests

ROOT = Path(__file__).resolve().parents[1]
BRONZE_DIR = ROOT / 'data' / 'bronze'
ANOS = range(2019, 2027)
BASE_URL = 'https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/SRAG'
FONTE = 'https://dadosabertos.saude.gov.br/dataset/srag-2019-a-2026'


def obter_url(ano):
    data = '23-03-2026' if ano <= 2024 else '30-11-2026'
    return f'{BASE_URL}/{ano}/INFLUD{ano % 100:02d}-{data}.csv'


def salvar_json(caminho, dados):
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding='utf-8')


def sha256(caminho):
    h = hashlib.sha256()
    with caminho.open('rb') as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b''):
            h.update(bloco)
    return h.hexdigest()


def baixar_arquivo(url, destino):
    temporario = destino.with_suffix('.csv.part')
    try:
        with requests.get(url, stream=True, timeout=(30, 300)) as resposta:
            resposta.raise_for_status()
            with temporario.open('wb') as f:
                for bloco in resposta.iter_content(chunk_size=1024 * 1024):
                    if bloco:
                        f.write(bloco)
            tamanho = temporario.stat().st_size
            esperado = resposta.headers.get('Content-Length')
            if not tamanho or (esperado and not resposta.headers.get('Content-Encoding') and tamanho != int(esperado)):
                raise ValueError('Download vazio ou incompleto.')
            with temporario.open('rb') as f:
                cabecalho = f.readline().strip().upper()
            if b'SG_UF_NOT' not in cabecalho:
                raise ValueError('Cabeçalho CSV inesperado.')
        temporario.replace(destino)
    finally:
        temporario.unlink(missing_ok=True)


def executar_bronze():
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    meta = BRONZE_DIR / 'metadados_coleta.json'
    meta.unlink(missing_ok=True)
    relatorio = []
    for ano in ANOS:
        url = obter_url(ano)
        destino = BRONZE_DIR / url.rsplit('/', 1)[-1]
        item = {'ano': ano, 'url': url, 'arquivo': destino.name}
        try:
            baixar_arquivo(url, destino)
            item.update(status='baixado', bytes=destino.stat().st_size,
                        sha256=sha256(destino), data_coleta=datetime.now(timezone.utc).isoformat())
        except (requests.RequestException, OSError, ValueError) as erro:
            item.update(status='erro', detalhe=str(erro))
        relatorio.append(item)
        print(ano, item['status'])
    completo = all(i['status'] == 'baixado' for i in relatorio)
    salvar_json(meta, {'fonte': FONTE, 'completo': completo, 'arquivos': relatorio})
    if not completo:
        raise RuntimeError('Bronze incompleta. Consulte os metadados antes de avançar.')
    print('Bronze validada: oito arquivos coletados.')


if __name__ == '__main__':
    executar_bronze()
