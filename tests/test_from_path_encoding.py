"""CommonMixin.from_path encoding tests (issue #113).

The file must be decoded the way an XML parser does (BOM, then the XML
declaration, UTF-8 by default), never with the locale encoding of the machine
(cp1252 on Windows).
"""

import pytest

from nfelib import CommonMixin
from nfelib.nfe.bindings.v4_0.ret_cons_stat_serv_v4_00 import RetConsStatServ

X_MOTIVO = "Serviço em Operação"
BODY = (
    '<retConsStatServ versao="4.00" xmlns="http://www.portalfiscal.inf.br/nfe">'
    f"<tpAmb>2</tpAmb><cStat>107</cStat><xMotivo>{X_MOTIVO}</xMotivo>"
    "</retConsStatServ>"
)
UTF8 = '<?xml version="1.0" encoding="UTF-8"?>'
LATIN1 = '<?xml version="1.0" encoding="ISO-8859-1"?>'


@pytest.mark.parametrize(
    "content",
    [
        pytest.param((UTF8 + BODY).encode("utf-8"), id="utf-8"),
        pytest.param((UTF8 + BODY).encode("utf-8-sig"), id="utf-8-bom"),
        pytest.param(BODY.encode("utf-8"), id="utf-8-undeclared"),
        pytest.param((LATIN1 + BODY).encode("iso-8859-1"), id="iso-8859-1"),
    ],
)
def test_from_path_honors_the_xml_encoding(content, tmp_path):
    path = tmp_path / "doc.xml"
    path.write_bytes(content)
    obj = CommonMixin.from_path(str(path))
    assert isinstance(obj, RetConsStatServ)
    assert obj.xMotivo == X_MOTIVO
