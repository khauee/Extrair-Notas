import pdfplumber
import pandas as pd
import re
import os
import pytesseract
import unicodedata

# 🔧 Ajuste do Tesseract (se necessário)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

PASTA_PDFS = r"C:\Users\pmmar\OneDrive\Área de Trabalho\Notas-Script\Extrair-Notas\Notas\Pdfs"

dados = []

# ---------------- CONFIGURAÇÕES ---------------- #

SECRETARIAS = [
    "SAUDE",
    "EDUCACAO",
    "GABINETE",
    "INFRAESTRUTURA",
    "ESPORTE",
    "DESENVOLVIMENTO ECONOMICO",
    "ASSISTENCIA SOCIAL",
    "ADMINISTRACAO",
    "FINANCAS"
]

# ---------------- FUNÇÕES ---------------- #

def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.upper()


def extrair_texto_pdf(caminho):
    texto = ""

    with pdfplumber.open(caminho) as pdf:
        for pagina in pdf.pages:
            conteudo = pagina.extract_text()
            if conteudo:
                texto += conteudo + "\n"

    # OCR se o PDF for imagem
    if texto.strip() == "":
        with pdfplumber.open(caminho) as pdf:
            for pagina in pdf.pages:
                imagem = pagina.to_image(resolution=300).original
                texto += pytesseract.image_to_string(imagem, lang="por")

    return texto


def extrair_prestador(texto):
    texto_norm = normalizar(texto)
    linhas = texto.splitlines()

    # 🥇 DANFSe Nacional — Nome / Nome Empresarial na linha seguinte
    for i, linha in enumerate(linhas):
        if "NOME / NOME EMPRESARIAL" in normalizar(linha):
            if i + 1 < len(linhas):
                nome = linhas[i + 1].strip()
                nome = re.sub(r"^\d{2,14}\s*", "", nome)  # remove CPF/CNPJ no início
                if len(nome) > 5:
                    return nome.title()

    # 🥈 PRESTADOR DO SERVIÇO + Nome:
    match = re.search(
        r"PRESTADOR DO SERVICO.*?NOME\s*:\s*(.+)",
        texto_norm,
        re.DOTALL
    )
    if match:
        nome = match.group(1).split("\n")[0]
        nome = re.split(
            r"(ENDERECO|CPF|CNPJ|INSCRICAO|EMAIL|BAIRRO|CIDADE)",
            nome
        )[0]
        return nome.strip().title()

    # 🥉 RAZÃO SOCIAL
    match = re.search(r"RAZAO SOCIAL\s*:\s*(.+)", texto_norm)
    if match:
        return match.group(1).split("\n")[0].title()

    # 🟡 FALLBACK — linha em maiúsculo longa que não seja prefeitura
    for linha in linhas[:40]:
        linha_limpa = linha.strip()
        if (
            linha_limpa.isupper()
            and len(linha_limpa) > 15
            and "PREFEITURA" not in linha_limpa
            and "MUNICIPIO" not in linha_limpa
            and "SECRETARIA" not in linha_limpa
        ):
            return linha_limpa.title()

    return "REVISAR"


def extrair_secretaria(texto):
    texto_norm = normalizar(texto)

    # 🥇 SECRETARIA DE ...
    match = re.search(
        r"SECRETARIA\s+(MUNICIPAL\s+)?DE\s+([A-Z ]+)",
        texto_norm
    )
    if match:
        return match.group(2).strip().title()

    # 🥈 FUNDO MUNICIPAL DE ...
    match = re.search(
        r"FUNDO\s+MUNICIPAL\s+DE\s+([A-Z ]+)",
        texto_norm
    )
    if match:
        return match.group(1).strip().title()

    # 🥉 PRESTOU SERVIÇOS PARA ...
    match = re.search(
        r"PRESTOU\s+SERVICOS\s+PARA\s+([A-Z ]+)",
        texto_norm
    )
    if match:
        return match.group(1).strip().title()

    # 🟡 Palavra solta (fallback)
    for sec in SECRETARIAS:
        if sec in texto_norm:
            return sec.title()

    return "REVISAR"


def extrair_descricao(texto):
    texto_norm = normalizar(texto)

    # Prioridade: DESCRIÇÃO DO SERVIÇO
    match = re.search(
        r"DESCRICAO DO SERVICO(.+?)(OUTRAS INFORMACOES|VALORES|IMPOSTOS|TOTAL)",
        texto_norm,
        re.DOTALL
    )

    if match:
        descricao = re.sub(r"\s+", " ", match.group(1))
        return descricao.capitalize()

    # Fallback: código do serviço (ex: 4.01-MEDICINA)
    for linha in texto.splitlines():
        if re.match(r"\d+\.\d+\s*-\s*[A-ZÁÉÍÓÚÃÕÇ ]+", linha, re.IGNORECASE):
            return linha.strip()

    return "REVISAR"


def extrair_valor(texto):
    valores = re.findall(r"\b\d{1,3}(?:\.\d{3})*,\d{2}\b", texto)

    if not valores:
        return "REVISAR"

    numeros = [float(v.replace(".", "").replace(",", ".")) for v in valores]
    maior = max(numeros)

    return f"{maior:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

# ---------------- PROCESSAMENTO ---------------- #

for arquivo in os.listdir(PASTA_PDFS):
    if arquivo.lower().endswith(".pdf"):
        caminho = os.path.join(PASTA_PDFS, arquivo)

        texto = extrair_texto_pdf(caminho)

        dados.append({
            "Prestador": extrair_prestador(texto),
            "Secretaria": extrair_secretaria(texto),
            "Descricao": extrair_descricao(texto),
            "Valor": extrair_valor(texto)
        })

# ---------------- PLANILHA ---------------- #

df = pd.DataFrame(dados)
df.to_excel("notas_fiscais.xlsx", index=False)

print("✅ Planilha gerada com sucesso!")
