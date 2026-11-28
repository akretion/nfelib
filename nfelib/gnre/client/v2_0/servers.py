# Hand-written: the GNRE WSDLs answer 403 without a client certificate, so
# this file is not produced by a servers_scraper like the other documents.
# ruff: noqa: D101
# ruff: noqa: E501

from __future__ import annotations  # Python 3.8 compat

from enum import Enum
from typing import TypedDict


class Endpoint(Enum):
    GNRELOTERECEPCAO = "GnreLoteRecepcao"
    GNRERESULTADOLOTE = "GnreResultadoLote"
    GNRECONFIGUF = "GnreConfigUF"


class ServerConfig(TypedDict):
    soap_version: str
    prod_endpoints: dict[Endpoint, str]
    dev_endpoints: dict[Endpoint, str]


# Manual de Integracao do Contribuinte GNRE v2.17, item 3.2 and chapter 4.
servers: dict[str, ServerConfig] = {
    "GNRE": {
        "soap_version": "1.2",
        "prod_endpoints": {
            Endpoint.GNRELOTERECEPCAO: "https://www.gnre.pe.gov.br/gnreWS/services/GnreLoteRecepcao",
            Endpoint.GNRERESULTADOLOTE: "https://www.gnre.pe.gov.br/gnreWS/services/GnreResultadoLote",
            Endpoint.GNRECONFIGUF: "https://www.gnre.pe.gov.br/gnreWS/services/GnreConfigUF",
        },
        "dev_endpoints": {
            Endpoint.GNRELOTERECEPCAO: "https://www.testegnre.pe.gov.br/gnreWS/services/GnreLoteRecepcao",
            Endpoint.GNRERESULTADOLOTE: "https://www.testegnre.pe.gov.br/gnreWS/services/GnreResultadoLote",
            Endpoint.GNRECONFIGUF: "https://www.testegnre.pe.gov.br/gnreWS/services/GnreConfigUF",
        },
    },
}


class SoapNamespaces(TypedDict):
    method: str  # WSDL operation, also sent as the SOAPAction HTTP header
    header_ns: str  # namespace of gnreCabecMsg (SOAP Header)
    body_ns: str  # namespace of gnreDadosMsg (SOAP Body)
    action: str  # action parameter of the Content-Type HTTP header


# SOAP namespaces per service and ambiente ("1" production, "2" homologation),
# read from the WSDLs of the portal (they answer only with a client
# certificate; copies in nfelib/gnre/wsdl/v2_0). Both ambientes use the
# production namespace, in the gnreCabecMsg header and in the gnreDadosMsg
# body alike, and the soapAction is "<namespace>/<operation>".
_OPERATIONS = {
    Endpoint.GNRELOTERECEPCAO: "processar",
    Endpoint.GNRERESULTADOLOTE: "consultar",
    Endpoint.GNRECONFIGUF: "consultar",
}


def _namespaces(endpoint: Endpoint) -> SoapNamespaces:
    namespace = f"http://www.gnre.pe.gov.br/webservice/{endpoint.value}"
    operation = _OPERATIONS[endpoint]
    return {
        "method": operation,
        "header_ns": namespace,
        "body_ns": namespace,
        "action": f"{namespace}/{operation}",
    }


soap_namespaces: dict[Endpoint, dict[str, SoapNamespaces]] = {
    endpoint: {"1": _namespaces(endpoint), "2": _namespaces(endpoint)}
    for endpoint in _OPERATIONS
}
