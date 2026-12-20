# zip-tax

[![Release](https://github.com/rangertaha/zip-tax/actions/workflows/release.yml/badge.svg)](https://github.com/rangertaha/zip-tax/actions/workflows/release.yml)
[![Coverage](https://img.shields.io/endpoint?url=https://rangertaha.github.io/zip-tax/coverage.json)](https://rangertaha.github.io/zip-tax/)
[![PyPI](https://img.shields.io/pypi/v/zip-tax)](https://pypi.org/project/zip-tax/)
[![Python](https://img.shields.io/pypi/pyversions/zip-tax)](https://pypi.org/project/zip-tax/)
[![Docs](https://img.shields.io/badge/docs-github.io-blue.svg)](https://rangertaha.github.io/zip-tax/)
[![License](https://img.shields.io/github/license/rangertaha/zip-tax)](https://github.com/rangertaha/zip-tax/blob/master/LICENSE)

A client library for the [Zip-Tax.com](https://www.zip.tax) sales tax [API](https://docs.zip.tax).

* Looks up rates by address, latitude and longitude, or postal code
* Uses API v6.0 by default, and older versions such as v4.0 with `version="v40"`
* Raises a separate exception for each API response code
* Reads response fields as attributes

Docs: https://rangertaha.github.io/zip-tax/

## Requirements

* Python 3.11 or newer
* A [Zip-Tax API key](https://www.zip.tax)

## Installation

```bash
pip install zip-tax
```

## Usage

Look up the rates for an address. The key is sent in the `X-API-KEY` header over https.

```python
import ziptax

zt = ziptax.ZipTax("YOUR_API_KEY")

info = zt.get(address="200 Spectrum Center Dr Irvine CA")

print(info.addressDetail.normalizedAddress)
for rate in info.baseRates:
    print(rate.jurType, rate.jurName, rate.rate)
for summary in info.taxSummaries:
    print(summary.summaryName, summary.rate)
```

Coordinates or a postal code work too. Postal codes are better passed as strings, so leading zeros are kept.

```python
info = zt.get(lat=33.65, lng=-117.74)
info = zt.get("92618", state="CA")
```

Any other API parameter can be passed as a keyword argument:

```python
info = zt.get(address="200 Spectrum Center Dr Irvine CA", historical="202401")
```

The v4.0 response has `results` instead of `baseRates`:

```python
zt = ziptax.ZipTax("YOUR_API_KEY", version="v40")
info = zt.get("92618")
for result in info.results:
    print(result.geoCity, result.taxSales)
```

### Errors

Each API response code has its own exception, and they all inherit from `ziptax.ZipTaxError`.

```python
try:
    info = zt.get("00000")
except ziptax.InvalidKey:
    print("check the API key")
except ziptax.RequestLimitMet:
    print("slow down")
except ziptax.ZipTaxError as err:
    print(err)
```

## Upgrading from 0.0.1

* Python 2 is no longer supported.
* The second argument of `ZipTax()` is now `version`. Passing the URL there still works but warns; use `url=`.
* Requests go to v6.0 over https by default, with the key in a header. 0.0.1 used v20; pass `version="v40"` for the legacy `rCode` and `results` shape.
* `import ziptax` then `ziptax.ZipTax(...)` works now. `from ziptax.ziptax import ZipTax` still works too.
* `get(zipcode=...)` still works but is deprecated; use `postalcode`.
* `ZipTaxError` no longer has a `msg` attribute; use `str(err)`.
* Response codes 104 and 105 now raise `InvalidPostalcode` and `InvalidFormat` instead of a generic error.
* A missing field raises `AttributeError`, not `KeyError`.
* Nested objects come back as `ZipTaxInfo` too, not plain dicts. Use `.data` for the dict.
* `str(err)` for a response error starts with the code, such as `101: Invalid key`.
* `ziptax.ziptax.URL` and the `ZIPTAX_*` constants are gone; see `ziptax.client.API_URL` and `RESPONSE_CODES`.

## License

MIT, see [LICENSE](https://github.com/rangertaha/zip-tax/blob/master/LICENSE).
