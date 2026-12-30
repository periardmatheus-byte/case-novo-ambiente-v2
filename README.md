# Case Novo Ambiente — Automação inteligente de tabelas de preços

Protótipo V2 do case de Matheus Malaquias Periard. Processamento local de PDF, OCR, comparação com leitura visual estruturada e revisão humana baseada em risco.

## Instalação

Python 3.12 recomendado. Instale Poppler (pdftotext) e Tesseract OCR 5 com idioma inglês e adicione ambos ao PATH. No Ubuntu:

    sudo apt-get update
    sudo apt-get install -y poppler-utils tesseract-ocr tesseract-ocr-eng

No Windows, instale essas ferramentas e verifique no PowerShell com `pdftotext -v` e `tesseract --version`.

    python -m venv .venv

Ative o ambiente: Windows PowerShell `.\.venv\Scripts\Activate.ps1`; Linux/macOS `source .venv/bin/activate`.

    python -m pip install -r requirements.txt

## Execução

A amostra fictícia está em exemplos/. Execute a partir da raiz:

    python hibrido.py exemplos/tabela_precos_ficticia.pdf --ref leitura_visual.tsv --out saida_v2
    python comparar.py exemplos/Tabela_Precos_Extraida.xlsx saida_v2/resultado.json saida_v2/comparacao.json
    python gerar_excel.py saida_v2/comparacao.json saida_v2/Tabela_Precos_V2.xlsx
    python testar.py exemplos/tabela_precos_ficticia.pdf
    python verificar_saida.py

A planilha gerada é uma versão portátil de revisão. O XLSX comparativo original, com controles adicionais, está em exemplos/. A execução também produz CSV, JSON, relatório de comparação e testes. No GitHub Actions, o fluxo executa os testes em cada push/PR e disponibiliza os resultados fictícios como artefato.

## Arquitetura

PDF → parser local + OCR → comparação por chave com referência visual → regras de consistência → classificação de risco → planilha para decisão humana.

Resultado esperado: 105 registros, 101 preços, 4 ausências, 90 risco baixo, 10 médio, 5 alto e 6 falhas injetadas detectadas. Nenhuma aprovação automática.

## Limitações e segurança

O parser foi construído para o layout específico da amostra. A referência visual TSV foi obtida com ChatGPT durante o case, não por uma API em execução. O hash do PDF impede reutilizar essa referência em outro documento. A integração com APIs de IA, histórico de fornecedores, ERP, controle de acesso e aprendizado supervisionado são propostas para produção, não funções implantadas. A conferência da amostra não substitui validação humana nem comprova acurácia em produção. Os ganhos estimados dependem de medição em piloto. Não envie preços reais, chaves de API ou dados comerciais ao repositório nem aos logs dos testes. Use somente os documentos fictícios da amostra. Revisores devem homologar correções antes de usar feedback em treinamento.

Fonte do PDF fictício fornecido no teste: https://drive.google.com/file/d/1SmOTpcJbjz8-kjiwZiI13li7yLzdT0uI/view

## Publicação

Crie um repositório vazio no GitHub, preferencialmente privado, por exemplo `case-novo-ambiente-v2`. Depois, dentro desta pasta:

    git init -b main
    git add .
    git commit -m "Protótipo V2 com validação e testes"
    git remote add origin https://github.com/SEU-USUARIO/case-novo-ambiente-v2.git
    git push -u origin main

Autentique com GitHub CLI ou pelo gerenciador de credenciais do Git. Para entrega externa, conceda acesso ao avaliador ou confirme autorização para tornar público somente o material fictício.
