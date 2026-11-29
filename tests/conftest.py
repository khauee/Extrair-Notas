import pytest

from exemplos.gerar_exemplos import NFA, NFSE, gerar_pdf


@pytest.fixture
def pasta_pdfs(tmp_path):
    pasta = tmp_path / "pdfs"
    gerar_pdf(pasta / "nfse.pdf", NFSE)
    gerar_pdf(pasta / "nfa.pdf", NFA)
    return pasta
