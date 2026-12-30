"""Protótipo reexecutável para os layouts do PDF fictício (não parser universal).
Uso: python extrair.py entrada.pdf --out saida
Requer PyMuPDF, Poppler (pdftotext), Tesseract OCR.
"""
import argparse, csv, json, re, subprocess, hashlib, tempfile
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal
import fitz

MONEY = r'\d{1,3}(?:\.\d{3})*(?:,\d{2})?|\d+(?:,\d{2})?'
PRICE = r'\d[\d.]*,\d{2}|sob consulta|—'
GRADES = ['Grade 1','Grade 2','Grade 3','Grade 4','Couro']
DIM = r'\d+\s*[×x]\s*\d+\s*[×x]\s*\d+'
def number(s): return float(Decimal(s.replace('.','').replace(',','.')))
def date(s): return datetime.strptime(s,'%d/%m/%Y').date()
def extract(path):
    doc=fitz.open(path); rows=[]; logs=[]
    if len(doc)!=5: raise ValueError('Layout não homologado: esperado documento de 5 páginas; encaminhar para revisão.')
    cover=doc[0].get_text()
    start=date(re.search(r'Vigência a partir de (\d{2}/\d{2}/\d{4})',cover).group(1))
    version=re.search(r'TABELA DE PREÇOS Nº\s*(\d+)',cover,re.I).group(1)
    def add(code,product,config,dim,variant,raw,page,method='Texto',note='',start_date=start,end='',kind='Tabela'):
        status='SEM PREÇO' if raw.lower() in ('—','sob consulta','-') else 'PENDENTE'
        reason=('Não ofertado' if raw in ('—','-') else 'Sob consulta') if status=='SEM PREÇO' else ''
        if note: reason='; '.join(filter(None,(reason,note)))
        rec=dict(produto=product,variacao=' / '.join(filter(None,[config,variant])),preco=None if status=='SEM PREÇO' else number(raw),codigo=code,medidas=dim,preco_original=raw,pagina=page,metodo=method,vigencia_inicio=str(start_date),vigencia_fim=str(end),tipo=kind,status=status,observacao=reason)
        rows.append(rec); return rec
    names={}
    for page in (2,3):
        layout=subprocess.check_output(['pdftotext','-f',str(page),'-l',str(page),'-layout',str(path),'-'],text=True)
        for line in layout.splitlines():
            if not re.match(r'^\s*[A-Z]{3}-\d+\s+',line): continue
            cols=re.split(r'\s{2,}',line.strip())
            code=cols[0]; prefix=code.split('-')[0]
            if len(cols)==9: names[prefix]=cols[1]; cols.pop(1)
            if len(cols)!=8 or prefix not in names: raise ValueError('Linha ambígua: '+line)
            _,config,dim,*vals=cols
            for grade,val in zip(GRADES,vals): add(code,names[prefix],config,dim,grade,val,page)
            if all(re.fullmatch(r'\d[\d.]*,\d{2}',x) for x in vals[:4]):
                for i in range(1,4):
                    if number(vals[i]) < number(vals[i-1])*0.8:
                        r=rows[-5+i];r['status']='REVISAR';r['observacao']='Grade inferior à anterior em mais de 20%; confirmar com fornecedor.'
    page=doc[3]; correction=page.get_text(clip=fitz.Rect(0,500,page.rect.width,650))
    promo_end=date(re.search(r'Promoção válida para pedidos até (\d{2}/\d{2}/\d{4})',page.get_text()).group(1))
    for clip in (fitz.Rect(35,100,295,500),fitz.Rect(295,100,570,500)):
        product=code=dim=''
        for line in page.get_text(clip=clip,sort=True).splitlines():
            line=line.strip()
            if re.match(r'^(Mesa |Cadeira |Banqueta |Aparador )',line): product=line
            m=re.match(r'^([A-Z]{3}-\d+)\s*·\s*(.+)$',line)
            if m: code,dim=m.groups(); continue
            if not re.search(r'\.\s*\.\s*\.',line):continue
            variant=re.split(r'\s*\.\s*\.',line,1)[0].strip().rstrip('*')
            vals=re.findall(r'R\$\s*('+MONEY+r')',line)
            if 'sob consulta' in line: vals=['sob consulta']
            if not vals or not code or not product: raise ValueError('Linha sem contexto: '+line)
            if len(vals)==2:
                add(code,product,dim,'',variant,vals[1],4,note='Promoção; preço-base impresso '+vals[0],end=promo_end,kind='Promoção')
                add(code,product,dim,'',variant,vals[0],4,start_date=promo_end+timedelta(days=1),kind='Tabela',note='Retorno ao preço-base após promoção')
            else: add(code,product,dim,'',variant,vals[0],4)
    for r in rows:
        if r['codigo']=='CAM-01' and r['variacao'].endswith('Couro'):
            m=re.search(r'\(CAM-01\), couro:\s*R\$\s*('+MONEY+r')',correction)
            if not m: raise ValueError('Correção esperada não localizada')
            r.update(preco=number(m.group(1)),status='REVISAR',observacao='Correção explícita na pág. 4; preço original na pág. 2.')
        if r['codigo']=='QUA-45' and r['variacao'].endswith('Travertino'):
            m=re.search(r'\(QUA-45\) sai de linha em (\d{2}/\d{2}/\d{4})',correction)
            r.update(vigencia_fim=str(date(m.group(1))),status='REVISAR',observacao='Descontinuação explícita; pedidos aceitos até a data final.')
    if doc[4].get_text().strip(): raise ValueError('Página de lançamento com layout diferente: revisar.')
    with tempfile.TemporaryDirectory() as tmp:
        img=Path(tmp)/'page.png';doc[4].get_pixmap(dpi=300).save(img)
        ocr=subprocess.check_output(['tesseract',str(img),'stdout','--psm','6','-l','eng'],text=True,stderr=subprocess.DEVNULL)
    for line in ocr.splitlines():
        if 'JUC-01' in line:
            m=re.search(r'JUC-01\s+(.+?)\s+('+DIM+r')',line)
            if not m: raise ValueError('OCR JUC-01 ambíguo')
            name='Poltrona Juçara'  # Dicionário de normalização revisado visualmente para JUC-01
            prices=re.findall(r'\d[\d.]*[,;]\d{2}',line[m.end():])
            if len(prices)!=4:raise ValueError('OCR: quatro preços esperados e Grade 4 indisponível; conferir imagem')
            prices.insert(3,'—')
            for grade,val in zip(GRADES,prices):
                r=add('JUC-01',name,'',m.group(2).replace('x','×'),grade,val.replace(';',','),5,'OCR',note='OCR: validar grafia, posição das grades e valor contra imagem.')
                if r['preco'] is not None:r['status']='REVISAR'
        elif 'CAL-01' in line:
            m=re.search(r'CAL-01\s+(.+?)\s+('+DIM+r')\s+(.+?)\s+(\d[\d.]*,\d{2})',line)
            if not m:raise ValueError('OCR CAL-01 ambíguo')
            name='Mesa de centro Calcário'  # Normalização visual de CAL-01
            dim=m.group(2).replace('x','×');finish='Freijó' if re.search(r'Freij',m.group(3),re.I) else m.group(3)
            r=add('CAL-01',name,'',dim,finish,m.group(4),5,'OCR',note='Conferir grafia e preço contra imagem.');r['status']='REVISAR'
        elif 'Travertino' in line and re.search(r'\d[\d.]*,\d{2}',line):
            r=add('CAL-01',name,'',dim,'Travertino',re.search(r'\d[\d.]*,\d{2}',line).group(),5,'OCR',note='Continuação OCR; conferir contra imagem.');r['status']='REVISAR'
    for r in rows:
        if r['codigo']=='ALE-65' and r['variacao'].endswith('Freijó'):r['status']='REVISAR'
    keys=[(r['codigo'],r['variacao'],r['vigencia_inicio']) for r in rows]
    if len(keys)!=len(set(keys)):raise ValueError('Chaves duplicadas')
    if len(rows)!=105 or sum(r['pagina']==5 for r in rows)!=7:raise ValueError(f'Contagem de controle divergente: {len(rows)} (esperado 105, 7 OCR).')
    return rows,dict(tabela=version,vigencia=str(start),paginas=len(doc),sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),ocr_bruto=ocr,condicoes=cover,correcoes=correction)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('pdf',type=Path);ap.add_argument('--out',type=Path,default=Path('saida'));args=ap.parse_args()
    rows,meta=extract(args.pdf);args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/'precos.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter=';');w.writeheader();w.writerows(rows)
    (args.out/'dados.json').write_text(json.dumps(dict(rows=rows,meta=meta),ensure_ascii=False,indent=2),encoding='utf-8')
    from collections import Counter
    print(len(rows),Counter(r['pagina'] for r in rows),Counter(r['status'] for r in rows))
if __name__=='__main__':main()
