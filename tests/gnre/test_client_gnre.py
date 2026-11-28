import base64
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest import mock

import pytest
import requests
import xmlschema
from lxml import etree
from xsdata.formats.dataclass.parsers import XmlParser

from nfelib.gnre.bindings.v2_0.config_uf_v1_00 import TconfigUf
from nfelib.gnre.bindings.v2_0.lote_gnre_recibo_v1_00 import TretLoteGnre
from nfelib.gnre.bindings.v2_0.lote_gnre_result_v2_00 import (
    GuiaSituacaoGuia,
    TresultLoteGnre,
)
from nfelib.gnre.bindings.v2_0.lote_gnre_v2_00 import TloteGnre
from nfelib.gnre.client.v2_0 import (
    GnreClient,
    GnreError,
    GnreRateLimitError,
    GnreResponseError,
)
from nfelib.gnre.client.v2_0.servers import Endpoint, soap_namespaces

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SCHEMAS = ROOT / "nfelib" / "gnre" / "schemas" / "v2_0"
LOTE_SAMPLE = ROOT / "nfelib" / "gnre" / "samples" / "v2_0" / "lote_gnre.xml"

GNRE_NS = "http://www.gnre.pe.gov.br"
SOAP12 = "http://www.w3.org/2003/05/soap-envelope"
NUMERO_RECIBO = "26260000012345"


def _payload(name):
    text = (FIXTURES / name).read_text()
    return text.split("?>", 1)[1].strip()


def soap_answer(name, wrapper="processarResponse", service="GnreLoteRecepcao"):
    """Wrap a fixture payload as an element child of the result element."""
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>'
        f'<soapenv:Envelope xmlns:soapenv="{SOAP12}"><soapenv:Body>'
        f'<ns1:{wrapper} xmlns:ns1="http://www.gnre.pe.gov.br/webservice/{service}">'
        f"{_payload(name)}</ns1:{wrapper}></soapenv:Body></soapenv:Envelope>"
    ).encode()


@pytest.fixture
def client():
    return GnreClient(
        ambiente="2",
        pkcs12_data=b"fake",
        pkcs12_password="",
        fake_certificate=True,
    )


def _sent(post):
    """Return location, parsed envelope and headers of the patched _post."""
    location = post.call_args.args[0]
    data = post.call_args.kwargs["data"]
    headers = post.call_args.kwargs["headers"]
    return location, etree.fromstring(data.encode()), headers


def _check_envelope(envelope, header_ns, body_ns, versao, payload_name):
    assert envelope.tag == f"{{{SOAP12}}}Envelope"
    cabec = envelope.find(f"{{{SOAP12}}}Header/{{{header_ns}}}gnreCabecMsg")
    assert cabec.findtext(f"{{{header_ns}}}versaoDados") == versao
    dados = envelope.find(f"{{{SOAP12}}}Body/{{{body_ns}}}gnreDadosMsg")
    assert len(dados) == 1
    payload = dados[0]
    assert payload.tag == f"{{{GNRE_NS}}}{payload_name}"
    return payload


@pytest.mark.parametrize(
    "fixture,schema",
    [
        ("lote_gnre_recibo.xml", "lote_gnre_recibo_v1.00.xsd"),
        ("lote_gnre_result_processado.xml", "lote_gnre_result_v2.00.xsd"),
        ("lote_gnre_result_rejeitado.xml", "lote_gnre_result_v2.00.xsd"),
        ("config_uf.xml", "config_uf_v1.00.xsd"),
    ],
)
def test_fixtures_validate_against_xsd(fixture, schema):
    xmlschema.XMLSchema(str(SCHEMAS / schema)).validate(str(FIXTURES / fixture))


def test_envia_lote_homologacao(client):
    lote = XmlParser().from_path(LOTE_SAMPLE, TloteGnre)
    answer = soap_answer("lote_gnre_recibo.xml")
    with mock.patch.object(GnreClient, "_post", return_value=answer) as post:
        recibo = client.envia_lote(lote)

    location, envelope, headers = _sent(post)
    assert (
        location == "https://www.testegnre.pe.gov.br/gnreWS/services/GnreLoteRecepcao"
    )
    assert headers["Content-Type"] == (
        "application/soap+xml;charset=utf-8;"
        'action="http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao/processar"'
    )
    assert headers["SOAPAction"] == "processar"
    payload = _check_envelope(
        envelope,
        "http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao",
        "http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao",
        "2.00",
        "TLote_GNRE",
    )
    assert payload.get("versao") == "2.00"
    xmlschema.XMLSchema(str(SCHEMAS / "lote_gnre_v2.00.xsd")).validate(payload)

    assert isinstance(recibo, TretLoteGnre)
    assert recibo.ambiente.value == "2"
    assert recibo.situacaoRecepcao.codigo == "100"
    assert recibo.recibo.numero == NUMERO_RECIBO
    assert recibo.recibo.dataHoraRecibo == "2026-07-15 10:30:00"
    assert recibo.recibo.tempoEstimadoProc == 30000
    assert client.last_request_xml == post.call_args.kwargs["data"]
    assert client.last_request_xml.startswith('<?xml version="1.0" encoding="UTF-8"?>')
    assert client.last_response_xml == answer.decode()


@pytest.mark.parametrize("kind", ["str", "bytes", "element"])
def test_envia_lote_producao_raw_xml(kind):
    client = GnreClient(
        ambiente="1", pkcs12_data=b"fake", pkcs12_password="", fake_certificate=True
    )
    raw = LOTE_SAMPLE.read_bytes()
    lote = {
        "str": raw.decode(),
        "bytes": raw,
        "element": etree.fromstring(raw),
    }[kind]
    answer = soap_answer("lote_gnre_recibo.xml")
    with mock.patch.object(GnreClient, "_post", return_value=answer) as post:
        recibo = client.envia_lote(lote)

    location, envelope, headers = _sent(post)
    assert location == "https://www.gnre.pe.gov.br/gnreWS/services/GnreLoteRecepcao"
    assert (
        'action="http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao/processar"'
        in (headers["Content-Type"])
    )
    payload = _check_envelope(
        envelope,
        "http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao",
        "http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao",
        "2.00",
        "TLote_GNRE",
    )
    cnpj = payload.find(f".//{{{GNRE_NS}}}CNPJ")
    assert cnpj.text == "99001100220051"
    assert recibo.recibo.numero == NUMERO_RECIBO


def test_envia_lote_invalid_input(client):
    with pytest.raises(TypeError):
        client.envia_lote(42)
    with pytest.raises(ValueError, match="TLote_GNRE"):
        client.envia_lote(f'<TConsLote_GNRE xmlns="{GNRE_NS}"/>')


def test_consulta_lote_processado(client):
    answer = soap_answer(
        "lote_gnre_result_processado.xml", "consultarResponse", "GnreResultadoLote"
    )
    with mock.patch.object(GnreClient, "_post", return_value=answer) as post:
        resultado = client.consulta_lote(NUMERO_RECIBO, incluir_pdf_guias=True)

    location, envelope, headers = _sent(post)
    assert (
        location == "https://www.testegnre.pe.gov.br/gnreWS/services/GnreResultadoLote"
    )
    assert headers["SOAPAction"] == "consultar"
    assert (
        'action="http://www.gnre.pe.gov.br/webservice/GnreResultadoLote/consultar"'
        in (headers["Content-Type"])
    )
    payload = _check_envelope(
        envelope,
        "http://www.gnre.pe.gov.br/webservice/GnreResultadoLote",
        "http://www.gnre.pe.gov.br/webservice/GnreResultadoLote",
        "1.00",
        "TConsLote_GNRE",
    )
    xmlschema.XMLSchema(str(SCHEMAS / "lote_gnre_consulta_v1.00.xsd")).validate(payload)
    values = {etree.QName(el).localname: el.text for el in payload}
    assert values == {
        "ambiente": "2",
        "numeroRecibo": NUMERO_RECIBO,
        "incluirPDFGuias": "S",
        "incluirArquivoPagamento": "N",
        "incluirNoticias": "N",
    }

    assert isinstance(resultado, TresultLoteGnre)
    assert resultado.situacaoProcess.codigo == "402"
    guia = resultado.resultado.guia[0]
    assert guia.situacaoGuia == GuiaSituacaoGuia.VALUE_0
    assert guia.codigoBarras == "85860000001700000000000000000000000000000001"
    assert guia.linhaDigitavel == "858600000014700000000000000000000000000000000017"
    assert guia.qrcodePayload.startswith("000201")
    assert guia.valorGNRE == "170.00"
    pdf = base64.b64decode(resultado.resultado.pdfGuias)
    assert pdf.startswith(b"%PDF")


def test_consulta_lote_rejeitado(client):
    answer = soap_answer(
        "lote_gnre_result_rejeitado.xml", "consultarResponse", "GnreResultadoLote"
    )
    with mock.patch.object(GnreClient, "_post", return_value=answer) as post:
        resultado = client.consulta_lote(
            "26260000012346",
            incluir_arquivo_pagamento=True,
            incluir_noticias=True,
        )

    payload = _sent(post)[1].find(f".//{{{GNRE_NS}}}TConsLote_GNRE")
    assert payload.findtext(f"{{{GNRE_NS}}}incluirPDFGuias") == "N"
    assert payload.findtext(f"{{{GNRE_NS}}}incluirArquivoPagamento") == "S"
    assert payload.findtext(f"{{{GNRE_NS}}}incluirNoticias") == "S"
    guia = resultado.resultado.guia[0]
    assert guia.situacaoGuia == GuiaSituacaoGuia.VALUE_1
    assert guia.codigoBarras is None
    motivo = guia.motivosRejeicao.motivo[0]
    assert motivo.codigo == "119"
    assert motivo.campo == "convenio"


def test_consulta_lote_invalid_recibo(client):
    with pytest.raises(ValueError, match="receipt"):
        client.consulta_lote("123")


def test_consulta_config_uf(client):
    answer = soap_answer("config_uf.xml", "consultarResponse", "GnreConfigUF")
    with mock.patch.object(GnreClient, "_post", return_value=answer) as post:
        config = client.consulta_config_uf(
            uf="sp", receita="100099", courier=True, tipos_gnre=True
        )

    location, envelope, headers = _sent(post)
    assert location == "https://www.testegnre.pe.gov.br/gnreWS/services/GnreConfigUF"
    assert (
        'action="http://www.gnre.pe.gov.br/webservice/GnreConfigUF/consultar"'
        in (headers["Content-Type"])
    )
    payload = _check_envelope(
        envelope,
        "http://www.gnre.pe.gov.br/webservice/GnreConfigUF",
        "http://www.gnre.pe.gov.br/webservice/GnreConfigUF",
        "1.00",
        "TConsultaConfigUf",
    )
    xmlschema.XMLSchema(str(SCHEMAS / "consulta_config_uf_v1.00.xsd")).validate(payload)
    assert payload.findtext(f"{{{GNRE_NS}}}uf") == "SP"
    receita = payload.find(f"{{{GNRE_NS}}}receita")
    assert receita.text == "100099"
    assert receita.get("courier") == "S"
    assert payload.findtext(f"{{{GNRE_NS}}}tiposGnre") == "S"

    assert isinstance(config, TconfigUf)
    assert config.situacaoConsulta.codigo == "450"
    assert config.receitas.receita[0].codigo == "100099"


def test_consulta_config_uf_without_receita(client):
    answer = soap_answer("config_uf.xml", "consultarResponse", "GnreConfigUF")
    with mock.patch.object(GnreClient, "_post", return_value=answer) as post:
        client.consulta_config_uf(uf="SP")
    payload = _sent(post)[1].find(f".//{{{GNRE_NS}}}TConsultaConfigUf")
    assert [etree.QName(el).localname for el in payload] == ["ambiente", "uf"]


def test_consulta_config_uf_invalid(client):
    with pytest.raises(ValueError):
        client.consulta_config_uf(uf="XX")
    with pytest.raises(ValueError, match="receita"):
        client.consulta_config_uf(uf="SP", receita="12")


def _http_response(status, headers=None, content=b""):
    response = requests.Response()
    response.status_code = status
    response.headers.update(headers or {})
    response._content = content
    return response


def test_rate_limit_raises_with_retry_after(client):
    # goes through the real xsdata transport, only the HTTP session is faked
    response = _http_response(429, {"Retry-After": "60"}, b"Too Many Requests")
    with (
        mock.patch.object(client._session, "post", return_value=response),
        pytest.raises(GnreRateLimitError) as error,
    ):
        client.consulta_lote(NUMERO_RECIBO)
    assert isinstance(error.value, GnreError)
    assert error.value.retry_after == "60"
    assert error.value.retry_after_seconds == 60.0
    assert "60" in str(error.value)
    assert "TConsLote_GNRE" in client.last_request_xml
    assert client.last_response_xml == "Too Many Requests"


def test_rate_limit_retry_after_formats():
    later = datetime.now(tz=timezone.utc) + timedelta(seconds=120)
    seconds = GnreRateLimitError(format_datetime(later, usegmt=True))
    assert 100 < seconds.retry_after_seconds <= 120
    assert GnreRateLimitError(None).retry_after_seconds is None
    assert GnreRateLimitError("soon").retry_after_seconds is None


def test_other_http_errors_are_reraised(client):
    response = _http_response(403, content=b"Forbidden")
    with (
        mock.patch.object(client._session, "post", return_value=response),
        pytest.raises(requests.HTTPError),
    ):
        client.consulta_config_uf(uf="SP")
    assert client.last_response_xml == "Forbidden"
    error = requests.HTTPError("no response")
    with (
        mock.patch.object(GnreClient, "_post", side_effect=error),
        pytest.raises(requests.HTTPError),
    ):
        client.consulta_config_uf(uf="SP")
    assert client.last_response_xml is None


def test_soap_fault(client):
    fault = (
        f'<env:Envelope xmlns:env="{SOAP12}"><env:Body><env:Fault>'
        "<env:Code><env:Value>env:Receiver</env:Value></env:Code>"
        '<env:Reason><env:Text xml:lang="pt">Erro interno</env:Text></env:Reason>'
        "</env:Fault></env:Body></env:Envelope>"
    ).encode()
    with (
        mock.patch.object(GnreClient, "_post", return_value=fault),
        pytest.raises(GnreResponseError) as error,
    ):
        client.consulta_lote(NUMERO_RECIBO)
    assert error.value.fault_code == "env:Receiver"
    assert error.value.fault_reason == "Erro interno"


def test_escaped_payload_is_accepted(client):
    # the manual example (item 3.4.1) shows the answer as text of gnreRetornoMsg
    escaped = etree.Element("gnreRetornoMsg")
    escaped.text = _payload("lote_gnre_recibo.xml")
    answer = (
        f'<soap:Envelope xmlns:soap="{SOAP12}"><soap:Body><!-- node 1 -->'
        "<gnreLoteRecepcaoResponse>"
        f"{etree.tostring(escaped, encoding='unicode')}"
        "</gnreLoteRecepcaoResponse></soap:Body></soap:Envelope>"
    ).encode()
    with mock.patch.object(GnreClient, "_post", return_value=answer):
        recibo = client.envia_lote(LOTE_SAMPLE.read_bytes())
    assert recibo.recibo.numero == NUMERO_RECIBO


@pytest.mark.parametrize(
    "answer,message",
    [
        (b"not xml", "not XML"),
        (b"<html><p>maintenance</p></html>", "no SOAP Body"),
        (
            f'<s:Envelope xmlns:s="{SOAP12}"><s:Body><r>'
            "<t>&lt;broken</t><u>&lt;other/&gt;</u></r></s:Body></s:Envelope>".encode(),
            "no TRetLote_GNRE",
        ),
    ],
)
def test_unexpected_answers(client, answer, message):
    with (
        mock.patch.object(GnreClient, "_post", return_value=answer),
        pytest.raises(GnreResponseError, match=message),
    ):
        client.envia_lote(LOTE_SAMPLE.read_bytes())


def test_certificate_adapter_is_mounted():
    client = GnreClient(ambiente="2", pkcs12_data=b"fake", pkcs12_password="secret")
    answer = soap_answer("config_uf.xml", "consultarResponse", "GnreConfigUF")
    adapter_path = "nfelib.gnre.client.v2_0.gnre.Pkcs12Adapter"
    with (
        mock.patch(adapter_path) as adapter,
        mock.patch.object(client._session, "mount") as mount,
        mock.patch.object(GnreClient, "_post", return_value=answer),
    ):
        client.consulta_config_uf(uf="SP")
    adapter.assert_called_once_with(pkcs12_data=b"fake", pkcs12_password="secret")
    mount.assert_called_once_with(
        "https://www.testegnre.pe.gov.br", adapter.return_value
    )


@pytest.mark.parametrize("endpoint", list(Endpoint))
@pytest.mark.parametrize("ambiente", ["1", "2"])
def test_namespaces_follow_the_official_wsdl(endpoint, ambiente):
    """The SOAP table matches the WSDL published by the portal."""
    wsdl = etree.parse(
        str(ROOT / "nfelib" / "gnre" / "wsdl" / "v2_0" / f"{endpoint.value}.wsdl")
    )
    target = wsdl.getroot().get("targetNamespace")
    operation = wsdl.find(".//{http://schemas.xmlsoap.org/wsdl/soap12/}operation")
    namespaces = soap_namespaces[endpoint][ambiente]
    assert namespaces["header_ns"] == target
    assert namespaces["body_ns"] == target
    assert namespaces["action"] == operation.get("soapAction")
    assert namespaces["action"].endswith("/" + namespaces["method"])
