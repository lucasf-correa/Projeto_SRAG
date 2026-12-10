from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import json
import pandas as pd
from .bronze import sha256, salvar_json, ANOS

ROOT = Path(__file__).resolve().parents[1]
SILVER_DIR = ROOT / 'data' / 'silver'
GOLD_DIR = ROOT / 'data' / 'gold'
CHUNK_SIZE = 100_000


def executar_gold():
    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    meta = GOLD_DIR / 'metadados_gold.json'
    meta.unlink(missing_ok=True)
    silver_meta = SILVER_DIR / 'metadados_silver.json'
    silver = json.loads(silver_meta.read_text(encoding='utf-8'))
    bronze_meta = ROOT / 'data' / 'bronze' / 'metadados_coleta.json'
    if silver['bronze_manifest_sha256'] != sha256(bronze_meta):
        raise ValueError('Silver desatualizada em relação à Bronze.')
    if not silver['completo'] or sorted(i['ano'] for i in silver['arquivos']) != list(ANOS):
        raise ValueError('Silver incompleta.')
    totais_ano, totais_uf = [], []
    for item in silver['arquivos']:
        arquivo = SILVER_DIR / item['arquivo']
        if sha256(arquivo) != item['sha256']:
            raise ValueError(f'Silver alterada: {arquivo.name}')
        total = 0
        contagem = Counter()
        for parte in pd.read_csv(arquivo, dtype={'ANO_ARQUIVO': 'int64', 'SG_UF_NOT': 'string'},
                                 usecols=['ANO_ARQUIVO', 'SG_UF_NOT'], chunksize=CHUNK_SIZE):
            if not parte['ANO_ARQUIVO'].eq(item['ano']).all():
                raise ValueError('Ano do arquivo inconsistente.')
            total += len(parte)
            grupos = parte.assign(uf=parte['SG_UF_NOT'].fillna('Não informada')).groupby('uf').size()
            contagem.update(grupos.to_dict())
        if total != item['linhas_gravadas'] or sum(contagem.values()) != total:
            raise ValueError('Totais inconsistentes entre Silver e Gold.')
        totais_ano.append({'ano': item['ano'], 'quantidade_registros': total})
        totais_uf.extend({'ano': item['ano'], 'uf': uf, 'quantidade_registros': n}
                         for uf, n in contagem.items())
        print(f'{item["ano"]}: {total:,} registros conciliados.')
    tabelas = {'registros_por_ano.csv': pd.DataFrame(totais_ano).sort_values('ano'),
               'registros_por_uf.csv': pd.DataFrame(totais_uf).sort_values(['ano', 'uf'])}
    for nome, tabela in tabelas.items():
        tabela.to_csv(GOLD_DIR / nome, index=False, encoding='utf-8-sig')
    salvar_json(meta, {'completo': True, 'gerado_em': datetime.now(timezone.utc).isoformat(),
        'silver_manifest_sha256': sha256(silver_meta), 'dimensao_geografica': 'UF de notificação (SG_UF_NOT)',
        'metrica': 'Contagem de linhas por ano do arquivo; não é incidência.',
        'perguntas': ['Quantos registros existem por ano do arquivo?',
                      'Como os registros se distribuem por UF de notificação em cada ano?'],
        'total_registros': sum(i['quantidade_registros'] for i in totais_ano),
        'arquivos': {nome: sha256(GOLD_DIR / nome) for nome in tabelas}})
    print('Gold validada.')


if __name__ == '__main__':
    executar_gold()
