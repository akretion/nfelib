# Copyright (C) 2023  Raphaël Valyi - Akretion <raphael.valyi@akretion.com.br>

from __future__ import annotations  # Python 3.8 compat

import base64
import os
import warnings
from os import environ
from pathlib import Path
from typing import Any

import xsdata
from lxml import etree
from xsdata.formats.dataclass.parsers import XmlParser
from xsdata.formats.dataclass.parsers.config import ParserConfig
from xsdata.formats.dataclass.serializers import XmlSerializer
from xsdata.formats.dataclass.serializers.config import SerializerConfig

__version__ = "3.4.0"


# mypy: disable-error-code = attr-defined
class CommonMixin:
    """Generic helper class. Can be overridden for specific documents."""

    schema_path = None
    namespace = None

    @classmethod
    def from_xml(cls, xml: str, config: ParserConfig = None) -> Any:
        """Parse xml and return an instance of the class."""
        if config is None:
            return XmlParser().from_string(xml)
        return XmlParser(config=config).from_string(xml)

    @classmethod
    def from_path(cls, path: str) -> Any:
        """Parse xml at given path and return an instance of the class."""
        # bytes: the parser honors the BOM/XML declaration, not the locale encoding
        return XmlParser().from_bytes(Path(path).read_bytes())

    @classmethod
    def schema_validation(cls, xml: str, schema_path: str | None = None) -> list:
        """Validate xml against xsd schema at given path."""
        validation_messages = []
        doc_etree = etree.fromstring(xml.encode("utf-8"))
        if schema_path is None:
            if cls.schema_path is not None:
                schema_path = cls.schema_path
            else:
                schema_path = cls._get_schema_path()
        xmlschema_doc = etree.parse(schema_path)
        parser = etree.XMLSchema(xmlschema_doc)

        if not parser.validate(doc_etree):
            for e in parser.error_log:
                validation_messages.append(e.message)
        return validation_messages

    @classmethod
    def _get_package(cls) -> str:
        return cls.__module__.split("nfelib.")[1].split(".bindings")[0].split("_")[0]

    @classmethod
    def _get_schema_path(cls) -> str:
        package = cls._get_package()
        if package == "nfe":
            return os.path.join(
                os.path.dirname(__file__),
                "nfe",
                "schemas",
                "v4_0",
                "nfe_v4.00.xsd",
            )
        if package == "nfse":
            # One layout per folder: v1_0 holds the current layout (1.01 since
            # the 2026-02-09 package), so the DPS schema keeps its published
            # file name. The layout recap is in CHANGELOG_SCHEMAS.md.
            return os.path.join(
                os.path.dirname(__file__),
                "nfse",
                "schemas",
                "v1_0",
                "DPS_v1.01.xsd",
            )
        if package == "mdfe":
            return os.path.join(
                os.path.dirname(__file__),
                "mdfe",
                "schemas",
                "v3_0",
                "mdfe_v3.00.xsd",
            )
        if package == "cte":
            return os.path.join(
                os.path.dirname(__file__),
                "cte",
                "schemas",
                "v4_0",
                "cte_v4.00.xsd",
            )
        if package == "bpe":
            return os.path.join(
                os.path.dirname(__file__),
                "bpe",
                "schemas",
                "v1_0",
                "bpe_v1.00.xsd",
            )
        if package == "nf3e":
            return os.path.join(
                os.path.dirname(__file__),
                "nf3e",
                "schemas",
                "v1_0",
                "nf3e_v1.00.xsd",
            )
        if package == "dce":
            return os.path.join(
                os.path.dirname(__file__),
                "dce",
                "schemas",
                "v1_0",
                "dce_v1.00.xsd",
            )
        if package == "nfgas":
            return os.path.join(
                os.path.dirname(__file__),
                "nfgas",
                "schemas",
                "v1_0",
                "nfgas_v1.00.xsd",
            )
        if package == "nfag":
            return os.path.join(
                os.path.dirname(__file__),
                "nfag",
                "schemas",
                "v1_0",
                "nfag_v1.00.xsd",
            )
        if package == "nfeabi":
            return os.path.join(
                os.path.dirname(__file__),
                "nfeabi",
                "schemas",
                "v1_0",
                "NFeABI_v1.00.xsd",
            )
        return "undef"

    @staticmethod
    def normalize_pkcs12(pkcs12_data: bytes | str) -> str:
        """Normalize a PKCS12 input to the base64 form erpbrasil.assinatura expects.

        Raw PFX bytes are accepted as well.

        Odoo stores the PFX in a Binary field (base64 when read), while some
        callers (e.g. the Odoo 18 core certificate module consumers) hand over
        the decoded PFX: both are accepted here, like erpbrasil's Certificado
        accepted a path, base64 or bytes.
        """
        if isinstance(pkcs12_data, bytes) and pkcs12_data[:1] == b"\x30":
            # ASN.1 SEQUENCE: a raw (DER) PFX, not base64 text
            return base64.b64encode(pkcs12_data)
        return pkcs12_data

    @classmethod
    def sign_xml(
        cls,
        xml: str,
        pkcs12_data: bytes | None = None,
        pkcs12_password: str | None = None,
        doc_id: str | None = None,
    ) -> str:
        """Sign xml file with pkcs12_data/pkcs12_password certificate.

        Sometimes you need to test with a real certificate.
        You can use the CERT_FILE and CERT_PASSWORD environment
        variables to do tests with a real certificate data.
        """
        try:
            from erpbrasil.assinatura import certificado as cert
            from erpbrasil.assinatura.assinatura import Assinatura
        except ImportError:
            raise (RuntimeError("erpbrasil.assinatura package is not installed!"))

        certificate = cert.Certificado(
            arquivo=environ.get("CERT_FILE", cls.normalize_pkcs12(pkcs12_data)),
            senha=environ.get("CERT_PASSWORD", pkcs12_password),
        )
        xml_etree = etree.fromstring(xml.encode("utf-8"))
        return Assinatura(certificate).assina_xml2(xml_etree, doc_id)

    def to_xml(
        self,
        indent: str = "  ",
        ns_map: dict | None = None,
        pkcs12_data: bytes | None = None,
        pkcs12_password: str | None = None,
        doc_id: str | None = None,
        pretty_print: str | None = None,  # deprecated
    ) -> str:
        """Serialize binding as xml. You can fill the signature params to sign it."""
        if xsdata.__version__.split(".")[0] in ("20", "21", "22", "23"):
            serializer = XmlSerializer(
                config=SerializerConfig(pretty_print=pretty_print)
            )
        else:
            # deal with pretty_print deprecation in xsdata >= 24:
            if indent is True:  # (means pretty_print was passed)
                indent = "  "
            if pretty_print:
                warnings.warn(
                    "Setting `pretty_print` is deprecated, use `indent` instead",
                    DeprecationWarning,
                )
                indent = "  "
            elif pretty_print is False:
                indent = ""

            if pkcs12_data:
                indent = ""

            serializer = XmlSerializer(config=SerializerConfig(indent=indent))

        if ns_map is None:
            if self.namespace:
                ns_map = {None: self.namespace}
            elif hasattr(self.Meta, "namespace"):
                ns_map = {None: self.Meta.namespace}
            else:
                package = self._get_package()
                ns_map = {None: f"http://www.portalfiscal.inf.br/{package}"}
        xml = serializer.render(obj=self, ns_map=ns_map)
        if pkcs12_data:
            return self.sign_xml(xml, pkcs12_data, pkcs12_password, doc_id=doc_id)
        return xml

    def validate_xml(self, schema_path: str | None = None) -> list:
        """Serialize binding as xml, validate it and return possible errors."""
        xml = self.to_xml()
        return self.schema_validation(xml, schema_path)

    def to_pdf(
        self,
        engine: str = "brazilfiscalreport",
        config: Any = None,  # (actually expects a DanfeConfig)
        pkcs12_data: bytes | None = None,
        pkcs12_password: str | None = None,
        doc_id: str | None = None,
    ) -> bytes:
        """Serialize binding into pdf bytes."""
        xml = self.to_xml()
        if pkcs12_data:
            xml = self.sign_xml(xml, pkcs12_data, pkcs12_password, doc_id)

        if engine == "brazilfiscalreport":
            try:
                from brazilfiscalreport.danfe import Danfe
            except ImportError:
                raise (RuntimeError("the BrazilFiscalReport package is not installed!"))
            return bytes(
                Danfe(
                    xml=xml,
                    config=config,
                ).output()
            )
        try:
            from erpbrasil.edoc.pdf import base
        except ImportError:
            raise (RuntimeError("the erpbrasil.edoc.pdf package is not installed!"))
        return base.ImprimirXml.imprimir(string_xml=xml)

    # this was an attempt to keep the signature inside the
    # binding before serializing it again. But at the moment it fails
    # because xsdata will serialize the Signature elements with their namespaces.
    # def sign(self, pkcs12_data: bytes = None, pkcs12_password: str = None,
    #     doc_id: str=None
    # ) -> str:
    #     xml = self.to_xml(indent=None)
    #     signed_xml = self.sign_xml(xml, pkcs12_data, pkcs12_password, element)
    #     nfe = self.from_xml(signed_xml)
    #     return nfe
