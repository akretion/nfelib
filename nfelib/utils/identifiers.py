"""Format checks for the identifiers the webservice clients receive."""

import re
from typing import Any

# Same patterns as TCnpj and TChNFe in the NF-e schemas: with the alphanumeric CNPJ
# (NT Conjunta 2025.001) only its two check digits are always numeric.
_CNPJ = re.compile(r"[0-9A-Z]{12}[0-9]{2}")
_CHAVE_ACESSO = re.compile(r"[0-9]{6}[0-9A-Z]{12}[0-9]{26}")


def is_cnpj(value: Any) -> bool:
    """Tell if value has the format of a CNPJ, numeric or alphanumeric."""
    return isinstance(value, str) and _CNPJ.fullmatch(value) is not None


def is_chave_acesso(value: Any) -> bool:
    """Tell if value has the format of a 44 characters access key."""
    return isinstance(value, str) and _CHAVE_ACESSO.fullmatch(value) is not None
