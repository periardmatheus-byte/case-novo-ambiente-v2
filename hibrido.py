"""MVP híbrido: adaptador local + leitura visual estruturada, confronto e decisão supervisionada.
A leitura visual TSV é um resultado do ChatGPT na amostra, não um serviço/API independente.
"""
import argparse,csv,json,time,hashlib,copy
from pathlib import Path
from collections import Counter
from extrair import extract
KEY=lambda r:(r['codigo'],r['variacao'],r['vigencia_inicio'])
START='2027-01-04'
SOURCE_HASH='fde2c2e6231d186d3c362d10688bb27bd2e4346b8a8afe732d3b36aa53b07add'
def visual(path):
    result=[]
    with path.open(encoding='utf8') as f:
        for row in csv.DictReader(f,delimiter='\t'):
            variants=row['variantes'].split('|'); prices=row['precos'].split('|')
            if len(variants)!=len(prices):raise ValueError('Referência desalinhada')
            for var,val in zip(variants,prices):
                r=dict(codigo=row['codigo'],produto=row['produto'],variacao=' / '.join(filter(None,[row['configuracao'],var])),pagina=int(row['pagina']),preco=float(val) if val else None,vigencia_inicio=START,vigencia_fim='')
                if r['codigo']=='QUA-45' and var=='Travertino':r['vigencia_fim']='2027-03-31'
                if r['codigo']=='ALE-65' and var=='Freijó':
                    r['vigencia_fim']='2027-01-31';result.append(r);r=dict(r,preco=1650.,vigencia_inicio='2027-02-01',vigencia_fim='')
                result.append(r)
    return result
def audit(rows,ref):
    a=Counter(map(KEY,rows));b=Counter(map(KEY,ref)); lookup={KEY(r):r for r in ref};issues=[]
    for k,n in a.items():
        if n>1:issues.append(('DUPLICADO',k))
        if k not in b:issues.append(('EXTRA',k))
    for k in b:
        if k not in a:issues.append(('OMITIDO',k))
    for r in rows:
        k=KEY(r);v=lookup.get(k)
        if v and any(r[x]!=v[x] for x in ('produto','preco','pagina','vigencia_fim')):issues.append(('DIVERGÊNCIA',k))
        if r['preco'] is not None and r['preco']<=0:issues.append(('PREÇO INVÁLIDO',k))
        if r['vigencia_fim'] and r['vigencia_fim']<r['vigencia_inicio']:issues.append(('VIGÊNCIA INVÁLIDA',k))
    return issues
def classify(r):
    if r['preco'] is None:return 'ALTO','Ausência de preço: não cadastrar valor; confirmar disponibilidade/consulta.'
    if r['codigo']=='JAT-02' and r['variacao'].endswith('Grade 2'):return 'ALTO','Anomalia: 1.389,00 impresso; fornecedor deve confirmar. Não inferir correção.'
    if r['status']=='REVISAR':return 'MÉDIO',r['observacao']
    return 'BAIXO','Sem exceção detectada; aprovação humana obrigatória.'
def run(pdf,refpath,out):
    if hashlib.sha256(pdf.read_bytes()).hexdigest()!=SOURCE_HASH:raise ValueError('Referência visual só é válida para esta versão do PDF. Obter nova leitura independente.')
    t=time.perf_counter();rows,meta=extract(pdf);t1=time.perf_counter()-t
    t=time.perf_counter();ref=visual(refpath);issues=audit(rows,ref);lookup={KEY(r):r for r in ref}
    if issues:raise ValueError(f'Bloqueado por divergências: {issues}')
    for r in rows:
        v=lookup[KEY(r)]; risk,reason=classify(r)
        r.update(preco_visual=v['preco'],conferencia='CONCORDA',risco=risk,motivo=reason,decisao='Pendente',revisor='',justificativa='',preco_aprovado=None)
    t2=time.perf_counter()-t
    out.mkdir(parents=True,exist_ok=True)
    result=dict(rows=rows,meta=meta,metrics=dict(tempo_extracao_s=t1,tempo_validacao_s=t2,tempo_leitura_visual='não cronometrado',referencia=len(ref),divergencias=len(issues),risco=dict(Counter(r['risco'] for r in rows))))
    (out/'resultado.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    for name,records in [('precos_v2.csv',rows),('referencia_visual.csv',ref)]:
        with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=records[0].keys(),delimiter=';');w.writeheader();w.writerows(records)
    tests=[]
    def test(name,mutate,expected):
        rs=copy.deepcopy(rows);mutate(rs);found=audit(rs,ref);assert expected in [x[0] for x in found],(name,found);tests.append({'teste':name,'resultado':'BLOQUEADO','regra':expected})
    test('Alterar preço',lambda x:x[0].update(preco=9000),'DIVERGÊNCIA')
    test('Omitir linha',lambda x:x.pop(0),'OMITIDO')
    test('Duplicar linha',lambda x:x.append(copy.deepcopy(x[0])),'DUPLICADO')
    test('Trocar preço ausente por zero',lambda x:next(r for r in x if r['preco'] is None).update(preco=0),'PREÇO INVÁLIDO')
    test('Inverter vigência',lambda x:x[0].update(vigencia_fim='2026-01-01'),'VIGÊNCIA INVÁLIDA')
    test('Trocar preço grade OCR',lambda x:next(r for r in x if r['codigo']=='JUC-01' and r['variacao']=='Grade 3').update(preco=5640),'DIVERGÊNCIA')
    (out/'testes.json').write_text(json.dumps(tests,ensure_ascii=False,indent=2),encoding='utf8')
    print(result['metrics']);print(tests)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pdf',type=Path);p.add_argument('--ref',type=Path,default=Path('leitura_visual.tsv'));p.add_argument('--out',type=Path,default=Path('saida_v2'));a=p.parse_args();run(a.pdf,a.ref,a.out)
