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


# SOAP namespaces per service and ambiente ("1" production, "2" homologation).
#
# The WSDLs require mutual TLS (they answer 403 without a client
# certificate), so these values are not read from them: they come from the
# open source nfephp-org/sped-gnre, used in production
# (lib/Sped/Gnre/Sefaz/LoteV2.php, Consulta.php and ConfigUf.php).
# The example of the manual (item 3.4.1) shows
# "http://www.gnre.pe.gov.br/wsdl/GnreLoteRecepcao" for gnreCabecMsg instead.
# Once the WSDLs are read with a certificate, adjust the values here only.
# Differences kept from sped-gnre: ConfigUf.php puts gnreCabecMsg in the
# webservice namespace and keeps the production namespace in the body for
# both ambientes.
soap_namespaces: dict[Endpoint, dict[str, SoapNamespaces]] = {
    Endpoint.GNRELOTERECEPCAO: {
        "1": {
            "method": "processar",
            "header_ns": "http://www.gnre.pe.gov.br/wsdl/processar",
            "body_ns": "http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao",
            "action": "http://www.gnre.pe.gov.br/webservice/GnreLoteRecepcao",
        },
        "2": {
            "method": "processar",
            "header_ns": "http://www.gnre.pe.gov.br/wsdl/processar",
            "body_ns": "http://www.testegnre.pe.gov.br/webservice/GnreLoteRecepcao",
            "action": "http://www.testegnre.pe.gov.br/webservice/GnreLoteRecepcao",
        },
    },
    Endpoint.GNRERESULTADOLOTE: {
        "1": {
            "method": "consultar",
            "header_ns": "http://www.gnre.pe.gov.br/wsdl/consultar",
            "body_ns": "http://www.gnre.pe.gov.br/webservice/GnreResultadoLote",
            "action": "http://www.gnre.pe.gov.br/webservice/GnreResultadoLote",
        },
        "2": {
            "method": "consultar",
            "header_ns": "http://www.gnre.pe.gov.br/wsdl/consultar",
            "body_ns": "http://www.testegnre.pe.gov.br/webservice/GnreResultadoLote",
            "action": "http://www.testegnre.pe.gov.br/webservice/GnreResultadoLote",
        },
    },
    Endpoint.GNRECONFIGUF: {
        "1": {
            "method": "consultar",
            "header_ns": "http://www.gnre.pe.gov.br/webservice/GnreConfigUF",
            "body_ns": "http://www.gnre.pe.gov.br/webservice/GnreConfigUF",
            "action": "http://www.gnre.pe.gov.br/webservice/GnreConfigUF",
        },
        "2": {
            "method": "consultar",
            "header_ns": "http://www.gnre.pe.gov.br/webservice/GnreConfigUF",
            "body_ns": "http://www.gnre.pe.gov.br/webservice/GnreConfigUF",
            "action": "http://www.testegnre.pe.gov.br/webservice/GnreConfigUF",
        },
    },
}
