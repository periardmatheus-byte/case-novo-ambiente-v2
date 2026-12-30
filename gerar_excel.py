"""Exporta resultado auditado para Excel portátil (openpyxl).
A planilha é de revisão, não aprova nem publica preços.
"""
import argparse
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

def exportar(origem, destino):
    dados = json.loads(Path(origem).read_text(encoding='utf-8'))
    w = Workbook()
    ws = w.active
    ws.title = 'Revisão'
    campos = [('produto','Produto'),('variacao','Variação'),('preco','Preço (R$)'),
              ('codigo','Código'),('pagina','Página'),('vigencia_inicio','Início'),
              ('vigencia_fim','Fim'),('preco_visual','Preço conferido (R$)'),
              ('conferencia','Conferência'),('risco','Risco'),('motivo','Motivo'),
              ('decisao','Decisão'),('revisor','Revisor'),('justificativa','Justificativa'),
              ('preco_aprovado','Preço aprovado (R$)'),('comparacao_v1','Comparação V1')]
    ws.append([titulo for _,titulo in campos])
    for r in dados['rows']:
        ws.append([r.get(campo) for campo,_ in campos])
    for cell in ws[1]:
        cell.fill = PatternFill('solid', fgColor='15374A')
        cell.font = Font(bold=True, color='FFFFFF')
        cell.alignment = Alignment(wrap_text=True)
    ws.freeze_panes='D2'
    ws.auto_filter.ref=ws.dimensions
    larguras=[30,35,16,14,10,15,15,19,16,14,70,20,22,40,19,18]
    for i, largura in enumerate(larguras,1):
        ws.column_dimensions[get_column_letter(i)].width=largura
    for row in ws.iter_rows(min_row=2):
        for i in (2,7,14):
            row[i].number_format='"R$" #,##0.00'
        cor={'ALTO':'FCE0D9','MÉDIO':'FFF1CC','BAIXO':'DDEFE8'}.get(row[9].value,'FFFFFF')
        row[9].fill=PatternFill('solid',fgColor=cor)
        row[10].alignment=Alignment(wrap_text=True)
        ws.row_dimensions[row[0].row].height=32
    dv=DataValidation(type='list',formula1='"Pendente,Aprovado,Reprovado"',allow_blank=False)
    dv.showErrorMessage=True
    dv.error='Selecione uma decisão da lista.'
    ws.add_data_validation(dv)
    dv.add(f'L2:L{ws.max_row}')
    s=w.create_sheet('Resumo')
    s.append(['Indicador','Valor'])
    s.append(['Registros',len(dados['rows'])])
    s.append(['Preços ausentes',sum(r['preco'] is None for r in dados['rows'])])
    s.append(['Aprovados inicialmente',0])
    for k,v in dados.get('metrics',{}).items():
        s.append([k,json.dumps(v,ensure_ascii=False) if isinstance(v,dict) else v])
    s.append(['Aviso','Revisão humana obrigatória. Esta planilha não autentica nem publica preços.'])
    s.column_dimensions['A'].width=40
    s.column_dimensions['B'].width=100
    destino=Path(destino)
    destino.parent.mkdir(parents=True,exist_ok=True)
    w.save(destino)
    print(f'Excel gerado: {destino}')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('origem',type=Path)
    p.add_argument('destino',type=Path)
    a=p.parse_args()
    exportar(a.origem,a.destino)
