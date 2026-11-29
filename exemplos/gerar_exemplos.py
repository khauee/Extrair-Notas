"""Gera PDFs de notas FICTÍCIAS (empresas, CNPJs e valores inventados) para
demonstrar e testar o projeto sem expor dados reais.

    python exemplos/gerar_exemplos.py
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

CHAVE_FICTICIA = "41260100000000000191550010000000011000000011123456"  # 50 dígitos

NFSE = [
    "DANFSe v1.0 - Documento Auxiliar da NFS-e",
    "Chave de Acesso da NFS-e",
    CHAVE_FICTICIA,
    "Número da NFS-e 123",
    "Data e Hora da Emissão da NFS-e 05/01/2026 10:32:11",
    "EMITENTE DA NFS-e",
    "CNPJ / CPF / NIF 00.000.000/0001-00",
    "Nome / Nome Empresarial",
    "CLINICA EXEMPLO SAUDE LTDA",
    "TOMADOR DO SERVIÇO",
    "CNPJ / CPF / NIF 00.000.000/0001-91",
    "Nome / Nome Empresarial",
    "FUNDO MUNICIPAL DE SAUDE DE CIDADE EXEMPLO",
    "SERVIÇO PRESTADO",
    "Descrição do Serviço",
    "Consulta médica em clínica geral - 20 atendimentos",
    "VALORES DA NFS-e",
    "Valor do Serviço Desconto Incondicionado Total de Retenções",
    "R$ 4.500,00 R$ 0,00 R$ 225,00",
    "Valor Líquido da NFS-e",
    "R$ 4.275,00",
]

NFA = [
    "NOTA FISCAL DE SERVIÇOS AVULSA - NFA",
    "Data de Emissão: 12/01/2026",
    "PRESTADOR DO SERVIÇO",
    "Nome: JOAO EXEMPLO DA SILVA Endereço: RUA DAS FLORES, 10",
    "CPF: 000.000.000-00",
    "TOMADOR DO SERVIÇO",
    "SECRETARIA MUNICIPAL DE INFRAESTRUTURA",
    "Descrição do Serviço",
    "Serviço de pedreiro - reforma de calçada",
    "DESCONTOS NA FONTE",
    "INSS 0,00 ISS 50,00",
    "Valor Bruto 1.000,00",
    "LÍQUIDO 950,00",
]


def gerar_pdf(caminho: Path, linhas: list[str]) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(caminho), pagesize=A4)
    c.setFont("Helvetica", 10)
    y = 800
    for linha in linhas:
        c.drawString(50, y, linha)
        y -= 16
    c.save()
    return caminho


def main() -> None:
    pasta = Path(__file__).parent / "pdfs"
    gerar_pdf(pasta / "nfse_ficticia.pdf", NFSE)
    gerar_pdf(pasta / "nfa_ficticia.pdf", NFA)
    print(f"PDFs fictícios gerados em {pasta}")


if __name__ == "__main__":
    main()
