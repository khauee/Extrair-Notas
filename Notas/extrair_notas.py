import pdfplumber
import pandas as pd
import re
import os
import pytesseract
import unicodedata

# 🔧 Ajuste se necessário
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
    "ASSISTENCIA SOCIAL"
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

    # Se não encontrou texto, usa OCR
    if texto.strip() == "":
        with pdfplumber.open(caminho) as pdf:
            for pagina in pdf.pages:
                imagem = pagina.to_image(resolution=300).original
                texto += pytesseract.image_to_string(imagem, lang="por")

    return texto


def maior_valor_monetario(texto):
    valores = re.findall(r"\b\d{1,3}(?:\.\d{3})*,\d{2}\b", texto)

    if not valores:
        return ""

    numeros = []
    for v in valores:
        numero = float(v.replace(".", "").replace(",", "."))
        numeros.append(numero)

    maior = max(numeros)
    return f"{maior:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def extrair_razao_social(texto):
    # Caso padrão: Nome/NomeEmpresarial na linha de cima
    match = re.search(
        r"Nome\/NomeEmpresarial\s*\n\s*([A-Z0-9\s\.\-&]+)",
        texto
    )
    if match:
        return match.group(1).strip()

    # Fallback: primeira linha em MAIÚSCULO
    for linha in texto.splitlines()[:15]:
        if linha.isupper() and len(linha.strip()) > 10:
            return linha.strip()

    return ""


def extrair_secretaria(texto):
    texto_norm = normalizar(texto)

    for sec in SECRETARIAS:
        if sec in texto_norm:
            return sec.title()

    return "REVISAR"


# ---------------- PROCESSAMENTO ---------------- #

for arquivo in os.listdir(PASTA_PDFS):
    if arquivo.lower().endswith(".pdf"):
        caminho = os.path.join(PASTA_PDFS, arquivo)

        texto = extrair_texto_pdf(caminho)

        razao = extrair_razao_social(texto)
        valor = maior_valor_monetario(texto)
        secretaria = extrair_secretaria(texto)

        dados.append({
            "Arquivo": arquivo,
            "Razão social": razao if razao else "REVISAR",
            "Secretaria": secretaria,
            "VALOR TOTAL DA NFS-e R$:": valor if valor else "REVISAR",
        })

# ---------------- PLANILHA ---------------- #

df = pd.DataFrame(dados)
df.to_excel("notas_fiscais.xlsx", index=False)

print("Planilha gerada com sucesso!")