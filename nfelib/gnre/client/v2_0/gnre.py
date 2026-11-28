"""SOAP 1.2 client for the GNRE Online webservices (Portal GNRE, SEFAZ-PE).

There are no xsdata SOAP bindings for GNRE (the WSDLs need mutual TLS to be
read), so the envelope is built with lxml and the answer is parsed by
looking up the expected payload element inside the SOAP Body, whatever the
namespace of the wrapping elements.
"""

from __future__ import annotations  # Python 3.9 compat

import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Optional, TypeVar, Union

from brazil_fiscal_client.fiscal_client import FiscalClient, TcodUfIbge
from lxml import etree
from requests.exceptions import HTTPError
from requests_pkcs12 import Pkcs12Adapter

from nfelib.gnre.bindings.v2_0.config_uf_v1_00 import TconfigUf
from nfelib.gnre.bindings.v2_0.consulta_config_uf_v1_00 import (
    TconsultaConfigUf,
    TconsultaConfigUfAmbiente,
)
from nfelib.gnre.bindings.v2_0.lote_gnre_consulta_v1_00 import (
    TconsLoteGnre,
    TconsLoteGnreAmbiente,
    TconsLoteGnreIncluirArquivoPagamento,
    TconsLoteGnreIncluirNoticias,
    TconsLoteGnreIncluirPdfguias,
)
from nfelib.gnre.bindings.v2_0.lote_gnre_recibo_v1_00 import TretLoteGnre
from nfelib.gnre.bindings.v2_0.lote_gnre_result_v2_00 import TresultLoteGnre
from nfelib.gnre.bindings.v2_0.lote_gnre_v2_00 import TloteGnre
from nfelib.gnre.bindings.v2_0.tipos_basico_gnre_v1_00 import TsimNao, Tuf
from nfelib.gnre.client.v2_0.servers import Endpoint, servers, soap_namespaces

_logger = logging.getLogger(__name__)

GNRE_NS = "http://www.gnre.pe.gov.br"
SOAP12_ENV_NS = "http://www.w3.org/2003/05/soap-envelope"
SERVER_KEY = "GNRE"
VERSAO_LOTE = "2.00"
VERSAO_CONSULTA = "1.00"

LoteInput = Union[TloteGnre, str, bytes, etree._Element]
T = TypeVar("T")

_PARSER = etree.XMLParser(
    resolve_entities=False, no_network=True, remove_blank_text=True
)


class GnreError(Exception):
    """Base class of the GNRE client errors."""


class GnreRateLimitError(GnreError):
    """HTTP 429: the portal limit of 500 requests per minute per IP was hit.

    Attributes:
        retry_after: raw value of the Retry-After HTTP header (or None).
    """

    def __init__(self, retry_after: Optional[str]):
        self.retry_after = retry_after
        super().__init__(
            "GNRE portal answered HTTP 429 (Too Many Requests), "
            f"Retry-After: {retry_after}"
        )

    @property
    def retry_after_seconds(self) -> Optional[float]:
        """Retry-After as seconds (it may be a delay or an HTTP date)."""
        if not self.retry_after:
            return None
        value = self.retry_after.strip()
        if value.isdigit():
            return float(value)
        try:
            moment = parsedate_to_datetime(value)
        except (TypeError, ValueError):
            return None
        return max(0.0, (moment - datetime.now(tz=timezone.utc)).total_seconds())


class GnreResponseError(GnreError):
    """The answer does not carry the expected payload (SOAP Fault included).

    Attributes:
        fault_code: SOAP Fault code value, when the answer is a Fault.
        fault_reason: SOAP Fault reason text, when the answer is a Fault.
    """

    def __init__(
        self,
        message: str,
        fault_code: Optional[str] = None,
        fault_reason: Optional[str] = None,
    ):
        self.fault_code = fault_code
        self.fault_reason = fault_reason
        super().__init__(message)


def _localname(element: etree._Element) -> str:
    return etree.QName(element).localname


class GnreClient(FiscalClient):
    """A façade for the GNRE Online webservices (leiaute 2.00).

    Example:
        client = GnreClient(
            ambiente="2",  # 1=production, 2=homologation
            pkcs12_data=pkcs12_bytes,
            pkcs12_password="password",
        )
        recibo = client.envia_lote(lote)
        resultado = client.consulta_lote(recibo.recibo.numero)
        config = client.consulta_config_uf(uf="SP")

    The request and response envelopes of the last call are kept in
    ``last_request_xml`` and ``last_response_xml`` (str).
    """

    def __init__(self, **kwargs: Any):
        # The portal is national (run by SEFAZ-PE); the UF is not sent in any
        # GNRE message, FiscalClient only requires a valid IBGE code.
        kwargs.setdefault("uf", TcodUfIbge.PE.value)
        kwargs.setdefault("versao", VERSAO_LOTE)
        super().__init__(service="gnre", **kwargs)
        self.last_request_xml: Optional[str] = None
        self.last_response_xml: Optional[str] = None

    ######################################
    # Webservices
    ######################################

    def envia_lote(self, lote: LoteInput) -> TretLoteGnre:
        """Send a lote of GNRE to GnreLoteRecepcao (asynchronous).

        Args:
            lote: TloteGnre binding, or its XML as str, bytes or lxml element.

        Returns:
            The receipt (TRetLote_GNRE); use recibo.numero in consulta_lote.
        """
        payload = self._lote_element(lote)
        return self._call(Endpoint.GNRELOTERECEPCAO, VERSAO_LOTE, payload, TretLoteGnre)

    def consulta_lote(
        self,
        numero_recibo: str,
        incluir_pdf_guias: bool = False,
        incluir_arquivo_pagamento: bool = False,
        incluir_noticias: bool = False,
    ) -> TresultLoteGnre:
        """Query GnreResultadoLote for the result of a lote.

        The manual asks to wait at least 30 seconds after envia_lote, and
        warns that incluir_pdf_guias makes the query slower.

        Returns:
            The lote result (TResultLote_GNRE), pdfGuias in base64.
        """
        numero_recibo = str(numero_recibo).strip()
        if not (numero_recibo.isdigit() and len(numero_recibo) in (10, 14)):
            raise ValueError(f"Invalid GNRE receipt number: {numero_recibo}")
        consulta = TconsLoteGnre(
            ambiente=TconsLoteGnreAmbiente(self.ambiente),
            numeroRecibo=numero_recibo,
            incluirPDFGuias=TconsLoteGnreIncluirPdfguias(
                "S" if incluir_pdf_guias else "N"
            ),
            incluirArquivoPagamento=TconsLoteGnreIncluirArquivoPagamento(
                "S" if incluir_arquivo_pagamento else "N"
            ),
            incluirNoticias=TconsLoteGnreIncluirNoticias(
                "S" if incluir_noticias else "N"
            ),
        )
        return self._call(
            Endpoint.GNRERESULTADOLOTE,
            VERSAO_CONSULTA,
            self._binding_element(consulta),
            TresultLoteGnre,
        )

    def consulta_config_uf(
        self,
        uf: str,
        receita: Optional[str] = None,
        courier: bool = False,
        tipos_gnre: bool = False,
    ) -> TconfigUf:
        """Query GnreConfigUF for the rules of a UF (optionally of a receita).

        Args:
            uf: UF abbreviation, e.g. "SP".
            receita: 6 digit receita code to restrict the answer.
            courier: ask the courier specific rule of the receita (100056).
            tipos_gnre: also return the GNRE types enabled per receita.

        Returns:
            The UF configuration (TConfigUf).
        """
        receita_obj = None
        if receita is not None:
            receita = str(receita).strip()
            if not (receita.isdigit() and len(receita) == 6):
                raise ValueError(f"Invalid GNRE receita code: {receita}")
            receita_obj = TconsultaConfigUf.Receita(
                value=receita, courier=TsimNao.S if courier else None
            )
        consulta = TconsultaConfigUf(
            ambiente=TconsultaConfigUfAmbiente(self.ambiente),
            uf=Tuf(uf.upper()),
            receita=receita_obj,
            tiposGnre=TsimNao.S if tipos_gnre else None,
        )
        return self._call(
            Endpoint.GNRECONFIGUF,
            VERSAO_CONSULTA,
            self._binding_element(consulta),
            TconfigUf,
        )

    ######################################
    # SOAP plumbing
    ######################################

    def _get_location(self, endpoint: Endpoint) -> str:
        server = servers[SERVER_KEY]
        endpoints = (
            server["prod_endpoints"]
            if self.ambiente == "1"
            else server["dev_endpoints"]
        )
        return endpoints[endpoint]

    def _binding_element(self, obj: Any) -> etree._Element:
        xml = self.serializer.render(obj=obj, ns_map={None: GNRE_NS})
        return etree.fromstring(xml.encode("utf-8"), parser=_PARSER)

    def _lote_element(self, lote: LoteInput) -> etree._Element:
        if isinstance(lote, TloteGnre):
            element = self._binding_element(lote)
        elif isinstance(lote, etree._Element):
            element = lote
        elif isinstance(lote, (str, bytes)):
            data = lote.encode("utf-8") if isinstance(lote, str) else lote
            element = etree.fromstring(data, parser=_PARSER)
        else:
            raise TypeError(
                "lote should be a TloteGnre binding or its XML "
                f"(str, bytes or lxml element), got {type(lote).__name__}"
            )
        if element.tag != f"{{{GNRE_NS}}}TLote_GNRE":
            raise ValueError(
                f"lote root should be {{{GNRE_NS}}}TLote_GNRE, got {element.tag}"
            )
        return element

    def _build_envelope(
        self, endpoint: Endpoint, versao_dados: str, payload: etree._Element
    ) -> str:
        ns = soap_namespaces[endpoint][self.ambiente]
        envelope = etree.Element(
            f"{{{SOAP12_ENV_NS}}}Envelope", nsmap={"soap12": SOAP12_ENV_NS}
        )
        header = etree.SubElement(envelope, f"{{{SOAP12_ENV_NS}}}Header")
        cabec = etree.SubElement(
            header, f"{{{ns['header_ns']}}}gnreCabecMsg", nsmap={None: ns["header_ns"]}
        )
        etree.SubElement(cabec, f"{{{ns['header_ns']}}}versaoDados").text = versao_dados
        body = etree.SubElement(envelope, f"{{{SOAP12_ENV_NS}}}Body")
        dados = etree.SubElement(
            body, f"{{{ns['body_ns']}}}gnreDadosMsg", nsmap={None: ns["body_ns"]}
        )
        dados.append(payload)
        return '<?xml version="1.0" encoding="UTF-8"?>' + etree.tostring(
            envelope, encoding="unicode"
        )

    def _headers(self, endpoint: Endpoint) -> dict:
        ns = soap_namespaces[endpoint][self.ambiente]
        return {
            "Content-Type": (
                f'application/soap+xml;charset=utf-8;action="{ns["action"]}"'
            ),
            "SOAPAction": ns["method"],
        }

    def _call(
        self,
        endpoint: Endpoint,
        versao_dados: str,
        payload: etree._Element,
        result_class: type[T],
    ) -> T:
        location = self._get_location(endpoint)
        self.last_request_xml = self._build_envelope(endpoint, versao_dados, payload)
        self.last_response_xml = None
        if not self.fake_certificate:
            self._session.mount(
                "https://" + location.split("/")[2],
                Pkcs12Adapter(
                    pkcs12_data=self.pkcs12_bytes,
                    pkcs12_password=self.pkcs12_password,
                ),
            )
        _logger.debug(f"Sending GNRE request to {location}")
        try:
            response = self._post(
                location, data=self.last_request_xml, headers=self._headers(endpoint)
            )
        except HTTPError as e:
            if e.response is not None:
                self.last_response_xml = e.response.content.decode(errors="replace")
                if e.response.status_code == 429:
                    raise GnreRateLimitError(e.response.headers.get("Retry-After"))
            raise
        self.last_response_xml = response.decode("utf-8", errors="replace")
        root_name = result_class.Meta.name  # type: ignore[attr-defined]
        element = self._extract_payload(response, root_name)
        return self.parser.from_bytes(etree.tostring(element), result_class)

    @staticmethod
    def _extract_payload(response: bytes, root_name: str) -> etree._Element:
        """Find the root_name element in the SOAP Body, namespace agnostic.

        The payload is usually an element child of the result element, but
        the manual (item 3.4.1) shows it as text of gnreRetornoMsg, so escaped
        XML is accepted as well.
        """
        try:
            root = etree.fromstring(response, parser=_PARSER)
        except etree.XMLSyntaxError as e:
            raise GnreResponseError(f"GNRE answer is not XML: {e}")
        body = next(
            (
                el
                for el in root.iter()
                if isinstance(el.tag, str) and _localname(el) == "Body"
            ),
            None,
        )
        if body is None:
            raise GnreResponseError("GNRE answer has no SOAP Body")
        for element in body.iter():
            if not isinstance(element.tag, str):
                continue
            name = _localname(element)
            if name == root_name:
                return element
            if name == "Fault":
                code = element.find(".//{*}Code/{*}Value")
                reason = element.find(".//{*}Reason/{*}Text")
                code_text = code.text if code is not None else None
                reason_text = reason.text if reason is not None else None
                raise GnreResponseError(
                    f"GNRE SOAP Fault {code_text}: {reason_text}",
                    fault_code=code_text,
                    fault_reason=reason_text,
                )
            text = (element.text or "").strip()
            if text.startswith("<"):
                try:
                    inner = etree.fromstring(text.encode("utf-8"), parser=_PARSER)
                except etree.XMLSyntaxError:
                    continue
                if _localname(inner) == root_name:
                    return inner
        raise GnreResponseError(f"GNRE answer has no {root_name} element")
