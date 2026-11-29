# Extrair-Notas

Lê notas fiscais em PDF (NFS-e, NFA, notas de produto), extrai favorecido,
especificação, secretaria, licitação, valor, data e chave de acesso, e gera uma
planilha de controle em Excel. O que for duvidoso é marcado para revisão
humana em vez de ser preenchido com um chute.

Nasceu como automação de estágio para reduzir o trabalho manual de digitar
notas numa planilha. Esta versão foi reorganizada para ser testável, segura e
fácil de rodar.

## Como funciona

```
PDF ──► texto (pdfplumber, OCR se for imagem) ──► extrator regex ──┐
 │                                                                  ├─► conferência ─► validação ─► .xlsx
 └──────────► Gemini (Vertex AI, saída em JSON) ───────────────────┘      (valor, data, chave)
```

| Modo | O que faz | Precisa de |
|---|---|---|
| `regex` | Só regras determinísticas. Offline e sem custo. | nada |
| `ia` | Só o Gemini. | projeto Google Cloud |
| `ambos` | Gemini + **conferência cruzada** com o regex: se valor, data ou chave divergem, a nota vai para revisão. | projeto Google Cloud |

Com `--modo auto` (padrão) usa `ambos` se `GOOGLE_CLOUD_PROJECT` estiver definido e `regex` caso contrário.

A saída tem duas abas: **Notas** (valor como número, data como data, linhas
amarelas = precisam de revisão, total no rodapé) e **Revisão** (cada pendência
com o motivo).

## Rodando

```bash
python -m venv .venv && .venv\Scripts\activate        # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

# Teste agora, sem configurar nada, com notas fictícias:
python -m extrair_notas --pdfs exemplos/pdfs --saida planilhas/teste.xlsx --modo regex

# Com suas notas:
python -m extrair_notas --pdfs pdfs --saida planilhas/notas.xlsx
```

`python -m extrair_notas --help` lista todas as opções (`--titulo`, `--orgao`, `--modelo`, `-v`).

### Usando a IA (Vertex AI)

1. Copie `.env.example` para `.env` e preencha `GOOGLE_CLOUD_PROJECT`.
2. Autentique **sem arquivo de chave**: `gcloud auth application-default login`.
3. Rode normalmente. O modelo e a região se trocam em `GEMINI_MODEL` e `GOOGLE_CLOUD_LOCATION`.

> **Segurança:** nunca coloque o `.json` de service account dentro do projeto.
> O `.gitignore` bloqueia `*.json` e `.env`, mas o ideal é a chave nem existir
> na pasta. Se uma chave já foi commitada ou compartilhada, revogue e gere outra.

### Privacidade

Notas fiscais contêm CNPJ, CPF, nomes e valores de terceiros. No modo `ia`/`ambos`
o PDF é enviado ao Google Cloud. Use apenas com autorização de quem é dono dos
dados. Os arquivos em `exemplos/` são **fictícios**; as pastas `pdfs/` e `planilhas/` ficam fora do Git.

## Decisões técnicas

- **Conferência cruzada.** A IA erra de forma silenciosa; o regex erra de forma diferente. Comparar os dois nos campos objetivos (valor, data, chave) transforma erro invisível em linha amarela.
- **`None` em vez de chute.** A versão antiga pegava "o maior número do texto" como valor, o que erra com base de cálculo ou total de tributos. Agora o valor vem de rótulos (`Valor do Serviço` → `LÍQUIDO` da NFA → `Valor Total da Nota`) e, sem rótulo, fica vazio e vai para revisão.
- **`Decimal`, não `float`**, para dinheiro.
- **Saída estruturada.** O Gemini recebe um esquema JSON e `temperature=0`; a resposta ainda é validada campo a campo (secretaria fora da lista, chave com tamanho errado, valor ilegível viram avisos).
- **Retentativa com espera crescente** para limite de cota (429) e erros 5xx, em vez de uma pausa fixa em toda nota.
- **Um PDF ruim não derruba o lote**; ele aparece na aba Revisão.
- **SDK atual.** `vertexai.generative_models` foi removido em 24/06/2026; o projeto usa `google-genai`.

## Limitações conhecidas

- O regex foi escrito para os layouts de nota comuns da região (DANFSe nacional, NFA, nota comum). Layouts muito diferentes caem em revisão, não em dado errado.
- Em nota escaneada o OCR (Tesseract) é opcional e menos preciso.
- Chave de acesso aceita 44 dígitos (NF-e) ou 50 (NFS-e nacional).
- Classificação de secretaria por itens (ex.: "cimento → infraestrutura") só existe no modo IA; o regex usa o destinatário.

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

A IA é testada com um cliente falso (resposta válida, JSON quebrado, 429 com
retentativa, erro sem retentativa), então os testes rodam offline e de graça.
A integração real com o Vertex AI depende do seu projeto e credenciais e deve
ser validada rodando o programa uma vez com uma nota de teste.

## Estrutura

```
extrair_notas/
  cli.py            linha de comando
  processamento.py  percorre a pasta e orquestra tudo
  texto_pdf.py      texto do PDF (+ OCR opcional)
  extrator_regex.py extração determinística
  extrator_ia.py    Gemini via google-genai, retentativas, validação da resposta
  prompt_ia.py      instruções e esquema JSON
  conferencia.py    validações, divergências IA×regex, duplicadas
  planilha.py       gera o .xlsx
  secretarias.py    lista única de secretarias e palavras-chave
exemplos/           notas fictícias e planilha de saída de exemplo
tests/              pytest
```
