import copy
import pickle
from importlib.metadata import version
from typing import Any
from urllib.parse import quote_plus

import pytest
import requests

import ziptax
from ziptax import ZipTax, ZipTaxError, ZipTaxInfo

V60_OK = {
    "metadata": {
        "version": "v60",
        "response": {"code": 100, "name": "RESPONSE_CODE_SUCCESS", "message": "Successful API Request."},
    },
    "baseRates": [
        {"rate": 0.06, "jurType": "US_STATE_SALES_TAX", "jurName": "CA"},
        {"rate": 0.0025, "jurType": "US_COUNTY_SALES_TAX", "jurName": "ORANGE"},
    ],
    "taxSummaries": [{"rate": 0.0775, "taxType": "SALES_TAX", "summaryName": "Total Base Sales Tax"}],
    "addressDetail": {"normalizedAddress": "200 Spectrum Center Dr, Irvine, CA 92618-5003, United States"},
}

LEGACY_OK = {
    "version": "v40",
    "rCode": 100,
    "results": [{"geoPostalCode": "92618", "geoCity": "IRVINE", "taxSales": 0.0775}],
}


class FakeResponse:
    def __init__(self, data: Any, status_code: int = 200) -> None:
        self._data = data
        self.status_code = status_code

    def json(self) -> Any:
        if isinstance(self._data, Exception):
            raise self._data
        return self._data


class FakeSession:
    def __init__(self, response: Any = None, exc: Exception | None = None) -> None:
        self.response = response
        self.exc = exc
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, **kwargs: Any) -> Any:
        self.calls.append({"url": url, **kwargs})
        if self.exc:
            raise self.exc
        return self.response


def client(response: Any = None, **kwargs: Any) -> tuple[ZipTax, FakeSession]:
    session = FakeSession(response, kwargs.pop("exc", None))
    return ZipTax("KEY", session=session, **kwargs), session  # type: ignore[arg-type]


def test_version_matches_metadata() -> None:
    assert ziptax.__version__ == version("zip-tax")


def test_package_exports_client() -> None:
    assert ziptax.ZipTax is ZipTax


def test_request_uses_https_header_key_and_timeout() -> None:
    zt, session = client(FakeResponse(V60_OK))
    zt.get(address="200 Spectrum Center Dr Irvine CA")
    call = session.calls[0]
    assert call["url"] == "https://api.zip-tax.com/request/v60"
    assert call["headers"] == {"X-API-KEY": "KEY"}
    assert call["timeout"] == ziptax.DEFAULT_TIMEOUT
    assert call["params"] == {"address": "200 Spectrum Center Dr Irvine CA"}
    assert "key" not in call["params"]


def test_version_and_url_options() -> None:
    zt, session = client(FakeResponse(LEGACY_OK), version="v40")
    zt.get("92618")
    assert session.calls[0]["url"] == "https://api.zip-tax.com/request/v40"
    assert session.calls[0]["params"] == {"postalcode": "92618", "key": "KEY"}

    zt, session = client(FakeResponse(LEGACY_OK), url="http://localhost/x")
    zt.get("92618")
    assert session.calls[0]["url"] == "http://localhost/x"


def test_postalcode_params_skip_unset() -> None:
    zt, session = client(FakeResponse(LEGACY_OK))
    zt.get(92618, state="CA", countryCode="USA")
    assert session.calls[0]["params"] == {"postalcode": 92618, "state": "CA", "countryCode": "USA"}


def test_lat_lng_lookup() -> None:
    zt, session = client(FakeResponse(V60_OK))
    zt.get(lat=33.65, lng=-117.74)
    assert session.calls[0]["params"] == {"lat": 33.65, "lng": -117.74}


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"lat": 33.65},
        {"postalcode": "92618", "lng": 1.0},
        {"state": "CA", "city": "Irvine"},
        {"address": ""},
        {"address": "   "},
        {"postalcode": ""},
        {"postalcode": "92618", "key": "OTHER"},
        {"postalcode": "11111", "zipcode": "22222"},
    ],
)
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_bad_lookup(kwargs: dict[str, Any]) -> None:
    zt, session = client(FakeResponse(V60_OK))
    with pytest.raises(ValueError):
        zt.get(**kwargs)
    assert session.calls == []


def test_v60_response() -> None:
    zt, _ = client(FakeResponse(V60_OK))
    info = zt.get(address="x")
    assert info.metadata.version == "v60"
    assert [r.jurName for r in info.baseRates] == ["CA", "ORANGE"]
    assert info.taxSummaries[0].rate == 0.0775
    assert info["addressDetail"]["normalizedAddress"].startswith("200 Spectrum")
    assert "baseRates" in info


def test_legacy_response() -> None:
    zt, _ = client(FakeResponse(LEGACY_OK))
    info = zt.get("92618")
    assert info.rCode == 100
    assert info.results[0].geoCity == "IRVINE"


@pytest.mark.parametrize("code", sorted(ziptax.ERRORS))
def test_every_error_code_raises_its_class(code: int) -> None:
    zt, _ = client(FakeResponse({"version": "v40", "rCode": code}))
    with pytest.raises(ziptax.ERRORS[code]) as err:
        zt.get("92618")
    assert err.value.code == code
    assert err.value.message == ziptax.RESPONSE_CODES[code]
    assert isinstance(err.value, ZipTaxError)


def test_v60_error_uses_api_message() -> None:
    body = {"metadata": {"response": {"code": 101, "message": "Key not found."}}}
    zt, _ = client(FakeResponse(body, status_code=401))
    with pytest.raises(ziptax.InvalidKey) as err:
        zt.get(address="x")
    assert str(err.value) == "101: Key not found."


@pytest.mark.parametrize(
    "body",
    [
        {"rCode": 999},
        {"rCode": True},
        {"rCode": 100.7},
        {"rCode": "abc"},
        {"results": []},
        {"metadata": None},
        {"metadata": {"response": {"code": None}}},
        {"metadata": {"response": {"code": "x"}}, "rCode": None},
    ],
)
def test_unknown_code(body: dict[str, Any]) -> None:
    zt, _ = client(FakeResponse(body))
    with pytest.raises(ZipTaxError, match="unknown response code"):
        zt.get("92618")


def test_non_json_response() -> None:
    zt, _ = client(FakeResponse(ValueError("no json"), status_code=502))
    with pytest.raises(ZipTaxError, match="HTTP 502: response is not JSON"):
        zt.get("92618")


def test_non_object_json() -> None:
    zt, _ = client(FakeResponse(["x"]))
    with pytest.raises(ZipTaxError, match="unexpected response"):
        zt.get("92618")


def test_network_error() -> None:
    zt, _ = client(exc=requests.ConnectionError("down"))
    with pytest.raises(ZipTaxError, match="request failed: down"):
        zt.get("92618")


def test_default_session() -> None:
    assert isinstance(ZipTax("KEY").session, requests.Session)


def test_info_missing_field_is_attribute_error() -> None:
    info = ZipTaxInfo({"a": 1})
    assert not hasattr(info, "b")
    assert getattr(info, "b", None) is None
    with pytest.raises(KeyError):
        info["b"]


def test_info_copy_and_pickle() -> None:
    info = ZipTaxInfo({"results": [{"a": 1}]})
    assert copy.deepcopy(info) == info
    assert pickle.loads(pickle.dumps(info)) == info
    assert info != {"results": []}
    assert repr(ZipTaxInfo({"a": 1})) == "ZipTaxInfo({'a': 1})"


def test_wrap_nested_lists() -> None:
    info = ZipTaxInfo({"x": [[{"a": 1}], 2]})
    assert info.x[0][0].a == 1
    assert info.x[1] == 2


def test_zipcode_alias_is_deprecated() -> None:
    zt, session = client(FakeResponse(LEGACY_OK))
    with pytest.warns(DeprecationWarning, match="use postalcode"):
        zt.get(zipcode="92618", state="CA")
    assert session.calls[0]["params"] == {"postalcode": "92618", "state": "CA"}


def test_old_import_path() -> None:
    from ziptax import ziptax as old

    assert old.ZipTax is ZipTax
    assert old.InvalidKey is ziptax.InvalidKey


def test_error_str_value_and_pickle() -> None:
    err = ziptax.InvalidKey("Key not found.")
    assert str(err) == "101: Key not found."
    assert err.value == "Key not found."
    again = pickle.loads(pickle.dumps(err))
    assert str(again) == "101: Key not found."
    assert str(ziptax.InvalidKey()) == "101: Key format is not valid or key not found"


@pytest.mark.parametrize(
    ("kwargs", "legacy"),
    [
        ({}, False),
        ({"version": "v40"}, True),
        ({"version": "V20"}, True),
        ({"version": "v100"}, False),
        ({"url": "https://api.zip-tax.com/request/v40"}, True),
        ({"version": "v40", "url": "https://api.zip-tax.com/request/v60"}, False),
        ({"url": "http://localhost/x"}, False),
    ],
)
def test_legacy_follows_the_url(kwargs: dict[str, Any], legacy: bool) -> None:
    zt, session = client(FakeResponse(LEGACY_OK), **kwargs)
    assert zt.legacy is legacy
    zt.get("92618")
    assert ("key" in session.calls[0]["params"]) is legacy


def test_network_error_hides_key() -> None:
    zt, _ = client(exc=requests.ConnectionError("failed: /request/v40?postalcode=1&key=KEY"), version="v40")
    with pytest.raises(ZipTaxError) as err:
        zt.get("92618")
    assert "KEY" not in str(err.value)
    assert "key=***" in str(err.value)
    assert err.value.__cause__ is None
    assert err.value.__context__ is None


def test_v60_null_code_falls_back_to_rcode() -> None:
    zt, _ = client(FakeResponse({"metadata": {"response": {"code": None}}, "rCode": 100}))
    assert zt.get("92618").rCode == 100


def test_lists_are_passed_through() -> None:
    zt, session = client(FakeResponse(V60_OK))
    zt.get(address="x", countryCode=["USA", "CAN"])
    assert session.calls[0]["params"]["countryCode"] == ["USA", "CAN"]


def test_info_mapping_methods() -> None:
    info = ZipTaxInfo({"a": 1, "b": {"c": 2}})
    assert list(info) == ["a", "b"]
    assert len(info) == 2
    assert dict(info) == {"a": 1, "b": ZipTaxInfo({"c": 2})}
    assert info.get("b").c == 2
    assert info.get("missing", 5) == 5
    with pytest.raises(TypeError):
        hash(info)


def test_string_code() -> None:
    zt, _ = client(FakeResponse({"rCode": " 100 "}))
    assert zt.get("92618").rCode == " 100 "


def test_network_error_hides_encoded_key() -> None:
    key = "ab+c/d=e f"
    url = f"https://api.zip-tax.com/request/v40?postalcode=1&key={quote_plus(key)}"
    session = FakeSession(None, requests.ConnectionError(f"failed: {url}"))
    zt = ZipTax(key, version="v40", session=session)  # type: ignore[arg-type]
    with pytest.raises(ZipTaxError) as err:
        zt.get("92618")
    message = str(err.value)
    assert quote_plus(key) not in message
    assert "key=***" in message


def test_url_as_second_argument_warns() -> None:
    with pytest.warns(DeprecationWarning):
        zt = ZipTax("KEY", "http://api.zip-tax.com/request/v20")
    assert zt.url == "http://api.zip-tax.com/request/v20"
    assert zt.version == "v20"
    assert zt.legacy


def test_legacy_url_with_query_string() -> None:
    zt = ZipTax("KEY", url="https://api.zip-tax.com/request/v40?format=json")
    assert zt.legacy
    assert zt.version == "v40"
