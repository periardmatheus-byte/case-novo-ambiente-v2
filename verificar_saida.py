import json
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook
p=Path('saida_v2')
d=json.loads((p/'comparacao.json').read_text(encoding='utf8'))
r=d['rows']
assert len(r)==105
assert sum(x['preco'] is None for x in r)==4
assert Counter(x['risco'] for x in r)=={'BAIXO':90,'MÉDIO':10,'ALTO':5}
assert all(x['decisao']=='Pendente' for x in r)
assert d['metrics']['divergencias']==0 and d['metrics']['divergencias_v1_v2']==0
assert len(d['testes'])==6 and all(t['resultado']=='BLOQUEADO' for t in d['testes'])
w=load_workbook(p/'Tabela_Precos_V2.xlsx',data_only=True)
assert w['Revisão'].max_row==106
assert sum(x[2] is None for x in list(w['Revisão'].values)[1:])==4
print('OK: 105 registros, 101 preços, 4 ausências, 6 testes, 0 aprovações.')
