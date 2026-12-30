import sys
from pathlib import Path
from collections import Counter
from extrair import extract
r,m=extract(Path(sys.argv[1]))
assert len(r)==105
assert Counter(x['pagina'] for x in r)=={2:45,3:30,4:23,5:7}
assert sum(x['preco'] is None for x in r)==4
assert sum(x['status']=='REVISAR' for x in r)==11
def find(code,variation):return [x for x in r if x['codigo']==code and x['variacao'].endswith(variation)]
assert find('JAT-02','Grade 2')[0]['preco']==1389 and find('JAT-02','Grade 2')[0]['status']=='REVISAR'
assert find('CAM-01','Couro')[0]['preco']==7940 and find('CAM-01','Couro')[0]['preco_original']=='7.490,00'
assert find('IPE-01','Couro')[0]['preco'] is None
assert find('QUA-45','Travertino')[0]['vigencia_fim']=='2027-03-31'
a,b=find('ALE-65','Freijó');assert (a['preco'],a['vigencia_fim'],b['preco'],b['vigencia_inicio'])==(1390,'2027-01-31',1650,'2027-02-01')
assert find('JUC-01','Grade 4')[0]['preco'] is None
assert find('JUC-01','Couro')[0]['preco']==7350
assert find('CAL-01','Travertino')[0]['preco']==4250
assert len({(x['codigo'],x['variacao'],x['vigencia_inicio']) for x in r})==len(r)
print('PASS: contagens, casos de correção, anomalia, ausência, vigência, OCR e chaves.')
