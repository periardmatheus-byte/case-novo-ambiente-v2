"""Compara o resultado híbrido com a planilha original, sem modificá-la."""
import sys,json
from pathlib import Path
import openpyxl
from hibrido import KEY
def compare(oldfile,resultfile,outfile):
    w=openpyxl.load_workbook(oldfile,data_only=True)['Preços'];old={}
    for v in list(w.values)[6:]:
        _,p,var,pr,c,med,raw,pg,m,start,end,typ,status,obs,dec,ap=v
        if not c:continue
        k=(c,var,str(start));assert k not in old
        old[k]=dict(produto=p,preco=pr,pagina=pg,vigencia_fim=end or '',status=status,decisao=dec)
    j=json.loads(Path(resultfile).read_text(encoding='utf8'));rows=j['rows'];assert set(old)==set(map(KEY,rows)),'Chaves diferentes'
    for x in rows:
        o=old[KEY(x)]
        x.update(preco_v1=o['preco'],status_v1=o['status'],comparacao_v1='IGUAL' if all(o[f]==x[f] for f in ['produto','preco','pagina','vigencia_fim']) else 'DIVERGENTE')
    j['metrics'].update(registros_v1=len(old),divergencias_v1_v2=sum(x['comparacao_v1']!='IGUAL' for x in rows),num_v1=sum(x['preco'] is not None for x in old.values()),revisar_v1=sum(x['status']=='REVISAR' for x in old.values()),sem_preco_v1=sum(x['preco'] is None for x in old.values()),aprovados_v1=sum(x['decisao']=='Aprovado' for x in old.values()))
    j['testes']=json.loads(Path(resultfile).with_name('testes.json').read_text(encoding='utf8'))
    Path(outfile).write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':compare(*sys.argv[1:])
