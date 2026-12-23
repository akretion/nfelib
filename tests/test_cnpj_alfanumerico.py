"""The clients must accept an alphanumeric CNPJ, alone or inside an access key."""

from unittest import mock

import pytest
from brazil_fiscal_client.fiscal_client import FiscalClient

from nfelib.mdfe.client.v3_0 import MdfeClient
from nfelib.nfe.client.v4_0.mde import MdeClient
from nfelib.nfe.client.v4_0.nfe import NfeClient
from nfelib.utils.identifiers import is_chave_acesso, is_cnpj

CNPJ = "12ABC34501DE35"
CHAVE = f"352612{CNPJ}550010000000011000000010"
JUSTIFICATIVA = "Justificativa com mais de 15 caracteres"


def _client(cls):
    return cls(
        ambiente="2",
        uf="35",
        pkcs12_data=b"fake",
        pkcs12_password="fake",
        fake_certificate=True,
    )


def test_nfe_consulta_documento():
    with mock.patch.object(FiscalClient, "send") as send:
        _client(NfeClient).consulta_documento(CHAVE)
    payload = send.call_args.args[2]["Body"]["nfeDadosMsg"]["content"][0]
    assert payload.chNFe == CHAVE


@pytest.mark.parametrize("cnpj_cpf", [CNPJ, None])
def test_nfe_eventos(cnpj_cpf):
    client = _client(NfeClient)
    for evento in (
        client.cancela_documento(CHAVE, "1" * 15, JUSTIFICATIVA, cnpj_cpf=cnpj_cpf),
        client.carta_correcao(CHAVE, "1", JUSTIFICATIVA, cnpj_cpf=cnpj_cpf),
    ):
        assert evento.infEvento.chNFe == CHAVE
        assert evento.infEvento.CNPJ == CNPJ


def test_nfe_inutilizacao():
    inut = _client(NfeClient).inutilizacao(CNPJ, "55", "1", "1", "2", JUSTIFICATIVA)
    assert inut.infInut.CNPJ == CNPJ


def test_mde_ciencia_da_operacao():
    client = _client(MdeClient)
    with mock.patch.object(client, "nfe_recepcao_envia_lote_evento") as envia:
        client.ciencia_da_operacao(chave=CHAVE, cnpj_cpf=CNPJ)
    inf_evento = envia.call_args.kwargs["lista_eventos"][0].infEvento
    assert inf_evento.chNFe == CHAVE
    assert inf_evento.CNPJ == CNPJ


def test_mdfe_consultas():
    client = _client(MdfeClient)
    with mock.patch.object(client, "send") as send:
        client.consulta_mdfe(CHAVE)
        assert send.call_args.args[1].chMDFe == CHAVE
        client.consulta_nao_encerrados(cnpj=CNPJ)
        assert send.call_args.args[1].CNPJ == CNPJ
    assert client._get_doc_autor(CNPJ, CHAVE) == {"CNPJ": CNPJ, "CPF": None}


def test_numeric_still_accepted():
    assert is_cnpj("11222333000181")
    assert is_chave_acesso("42230675277525000259550010000364481754015406")


@pytest.mark.parametrize(
    "cnpj",
    [None, "", "12abc34501de35", "12ABC34501DEXX", "12.ABC.345/01DE-35", CNPJ + "\n"],
)
def test_invalid_cnpj(cnpj):
    assert not is_cnpj(cnpj)


@pytest.mark.parametrize(
    "chave", [None, "", CHAVE.lower(), CHAVE[:-1], CHAVE + "0", "A" + CHAVE[1:]]
)
def test_invalid_chave(chave):
    assert not is_chave_acesso(chave)
