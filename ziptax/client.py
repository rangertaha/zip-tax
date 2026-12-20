from __future__ import annotations

import re
import warnings
from collections.abc import Iterator
from typing import Any
from urllib.parse import quote, quote_plus, urlsplit

import requests

__all__ = [
    "API_URL",
    "DEFAULT_TIMEOUT",
    "DEFAULT_VERSION",
    "ERRORS",
    "RESPONSE_CODES",
    "AddressIncomplete",
    "ApiError",
    "FeatureNotEnabled",
    "InternationalNotEnabled",
    "InvalidCity",
    "InvalidFormat",
    "InvalidHistorical",
    "InvalidKey",
    "InvalidPostalcode",
    "InvalidState",
    "NoResult",
    "ProductRulesNotEnabled",
    "RequestLimitMet",
    "ZipTax",
    "ZipTaxError",
    "ZipTaxInfo",
    "ZipTaxResponseError",
]

API_URL = "https://api.zip-tax.com/request/{version}"
DEFAULT_VERSION = "v60"
DEFAULT_TIMEOUT = 10.0

RESPONSE_CODES = {
    100: "Successful API Request",
    101: "Key format is not valid or key not found",
    102: "State format is not valid",
    103: "City format is not valid",
    104: "Postal code format is not valid",
    105: "Query string format is not valid",
    106: "Unknown API error",
    107: "Version or feature not enabled for this plan",
    108: "Request limit met",
    109: "Address, coordinates or postal code did not resolve",
    110: "No result found",
    111: "Historical date format is not valid",
    112: "International lookups not enabled",
    113: "Product rules not enabled",
}


class ZipTaxError(Exception):
    """Base class for request and API errors."""


class ZipTaxResponseError(ZipTaxError):
    """The API answered with an error response code."""

    code = 0

    def __init__(self, message: str | None = None) -> None:
        self.message = message or RESPONSE_CODES.get(self.code, "Unknown response code")
        super().__init__(self.message)

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"

    @property
    def value(self) -> str:
        """The message, under its 0.0.1 name."""
        return self.message


class InvalidKey(ZipTaxResponseError):
    code = 101


class InvalidState(ZipTaxResponseError):
    code = 102


class InvalidCity(ZipTaxResponseError):
    code = 103


class InvalidPostalcode(ZipTaxResponseError):
    code = 104


class InvalidFormat(ZipTaxResponseError):
    code = 105


class ApiError(ZipTaxResponseError):
    code = 106


class FeatureNotEnabled(ZipTaxResponseError):
    code = 107


class RequestLimitMet(ZipTaxResponseError):
    code = 108


class AddressIncomplete(ZipTaxResponseError):
    code = 109


class NoResult(ZipTaxResponseError):
    code = 110


class InvalidHistorical(ZipTaxResponseError):
    code = 111


class InternationalNotEnabled(ZipTaxResponseError):
    code = 112


class ProductRulesNotEnabled(ZipTaxResponseError):
    code = 113


ERRORS: dict[int, type[ZipTaxResponseError]] = {
    cls.code: cls
    for cls in (
        InvalidKey,
        InvalidState,
        InvalidCity,
        InvalidPostalcode,
        InvalidFormat,
        ApiError,
        FeatureNotEnabled,
        RequestLimitMet,
        AddressIncomplete,
        NoResult,
        InvalidHistorical,
        InternationalNotEnabled,
        ProductRulesNotEnabled,
    )
}


def _wrap(value: Any) -> Any:
    if isinstance(value, dict):
        return ZipTaxInfo(value)
    if isinstance(value, list):
        return [_wrap(item) for item in value]
    return value


class ZipTaxInfo:
    """A response, with its fields readable as attributes or keys.

    Nested objects come back as ``ZipTaxInfo`` too, and lists of objects
    as lists of ``ZipTaxInfo``. The raw dict is in ``data``, so a field
    named ``data`` has to be read as ``info["data"]``. Changes to the
    nested wrappers aren't kept; change ``data`` instead.
    """

    __hash__ = None  # type: ignore[assignment]

    def __init__(self, data: dict[str, Any]) -> None:
        self.data = data

    def __getattr__(self, name: str) -> Any:
        # Read data through __dict__ so a half-built object (copy, pickle)
        # raises AttributeError instead of recursing.
        try:
            return _wrap(self.__dict__["data"][name])
        except KeyError:
            raise AttributeError(name) from None

    def __getitem__(self, key: str) -> Any:
        return _wrap(self.data[key])

    def __contains__(self, key: object) -> bool:
        return key in self.data

    def __iter__(self) -> Iterator[str]:
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    def keys(self) -> Any:
        return self.data.keys()

    def get(self, key: str, default: Any = None) -> Any:
        return _wrap(self.data.get(key, default))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, ZipTaxInfo):
            return self.data == other.data
        return NotImplemented

    def __repr__(self) -> str:
        return f"ZipTaxInfo({self.data!r})"


def _response_code(data: dict[str, Any]) -> tuple[int | None, str | None]:
    # v60 puts the code under metadata.response; v50 and earlier use rCode.
    metadata = data.get("metadata")
    response = metadata.get("response") if isinstance(metadata, dict) else None
    if isinstance(response, dict):
        code = _int(response.get("code"))
        if code is not None:
            return code, response.get("message")
    return _int(data.get("rCode")), None


def _int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    return None


def _version_number(text: str) -> int | None:
    match = re.search(r"(?:^|/)v(\d+)/?$", urlsplit(text.strip()).path, re.IGNORECASE)
    return int(match.group(1)) if match else None


class ZipTax:
    """Zip-Tax.com API client.

    :param key: your Zip-Tax API key.
    :param version: API version, such as ``"v60"`` (default) or ``"v40"``.
    :param url: full request URL, overriding ``version``.
    :param timeout: seconds to wait for the API.
    :param session: a ``requests.Session`` to reuse connections.
    """

    def __init__(
        self,
        key: str,
        version: str = DEFAULT_VERSION,
        url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        session: requests.Session | None = None,
    ) -> None:
        if url is None and version.lower().startswith(("http://", "https://")):
            # 0.0.1 took the URL as the second argument.
            warnings.warn(
                "passing the URL as the second argument is deprecated; use url=",
                DeprecationWarning,
                stacklevel=2,
            )
            url, version = version, DEFAULT_VERSION
        self.key = key
        self.url = url or API_URL.format(version=version)
        number = _version_number(self.url)
        self.version = f"v{number}" if url and number is not None else version
        self.timeout = timeout
        self.session = session or requests.Session()

    @property
    def legacy(self) -> bool:
        """Whether the URL is for a version before v60, which also gets the key as a query parameter."""
        number = _version_number(self.url)
        return number is not None and number < 60

    def get(
        self,
        postalcode: str | int | None = None,
        state: str | None = None,
        city: str | None = None,
        *,
        address: str | None = None,
        lat: float | None = None,
        lng: float | None = None,
        **params: Any,
    ) -> ZipTaxInfo:
        """Look up sales tax rates.

        Give an ``address``, ``lat`` and ``lng``, or a ``postalcode``
        (with optional ``state`` and ``city``). Any other API parameter,
        such as ``countryCode`` or ``historical``, can be passed as a
        keyword argument. ``zipcode`` is still accepted for ``postalcode``.

        :raises ValueError: no address, coordinates or postal code given,
            only one of ``lat`` and ``lng``, or a ``key`` parameter.
        :raises ZipTaxResponseError: the API returned an error code.
        :raises ZipTaxError: the request failed or the reply wasn't understood.
        """
        if "key" in params:
            raise ValueError("pass the key to ZipTax(), not to get()")
        if "zipcode" in params:
            warnings.warn("zipcode is deprecated, use postalcode", DeprecationWarning, stacklevel=2)
            zipcode = params.pop("zipcode")
            if postalcode is not None:
                raise ValueError("give postalcode or zipcode, not both")
            postalcode = zipcode
        if (lat is None) != (lng is None):
            raise ValueError("give both lat and lng")

        if isinstance(address, str):
            address = address.strip()
        if isinstance(postalcode, str):
            postalcode = postalcode.strip()
        if not address and postalcode in (None, "") and lat is None:
            raise ValueError("give an address, lat and lng, or a postalcode")

        query: dict[str, Any] = {
            "postalcode": postalcode,
            "state": state,
            "city": city,
            "address": address,
            "lat": lat,
            "lng": lng,
            **params,
        }
        query = {k: v for k, v in query.items() if v is not None and v != ""}
        if self.legacy:
            # Older versions also get the key as a query parameter, as 0.0.1 sent it.
            query["key"] = self.key

        failure = None
        try:
            resp = self.session.get(
                self.url,
                params=query,
                headers={"X-API-KEY": self.key},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            failure = str(exc)
        if failure is not None:
            # The request URL can hold the key, so keep it out of the message, and raise
            # outside the except block so the original error isn't kept as __context__.
            detail = re.sub(r"([?&]key=)[^&\s'\"]*", r"\1***", failure)
            if self.key:
                for form in {self.key, quote_plus(self.key), quote(self.key, safe="")}:
                    detail = detail.replace(form, "***")
            raise ZipTaxError(f"request failed: {detail}")

        try:
            data = resp.json()
        except ValueError:
            raise ZipTaxError(f"HTTP {resp.status_code}: response is not JSON") from None
        if not isinstance(data, dict):
            raise ZipTaxError(f"HTTP {resp.status_code}: unexpected response")

        code, message = _response_code(data)
        if code == 100:
            return ZipTaxInfo(data)
        if code in ERRORS:
            raise ERRORS[code](message)
        raise ZipTaxError(f"HTTP {resp.status_code}: unknown response code {code}")
