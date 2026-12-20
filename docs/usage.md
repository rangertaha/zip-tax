# Usage

## Installation

```bash
pip install zip-tax
```

## Looking up rates

Create a client with your API key, then look up rates by address, coordinates or postal code. The key is sent in the `X-API-KEY` header over https.

```python
import ziptax

zt = ziptax.ZipTax("YOUR_API_KEY")

info = zt.get(address="200 Spectrum Center Dr Irvine CA")
info = zt.get(lat=33.65, lng=-117.74)
info = zt.get("92618", state="CA")
```

Postal-code lookups are less accurate than an address, since one postal code can cover several tax jurisdictions.

Any other API parameter, such as `countryCode`, `historical` or `taxabilityCode`, can be passed as a keyword argument:

```python
info = zt.get(address="200 Spectrum Center Dr Irvine CA", historical="202401")
```

## Reading the response

`get` returns a {class}`ziptax.ZipTaxInfo`. Fields read as attributes or keys, nested objects come back as `ZipTaxInfo`, and the raw dict is in `data`.

```python
print(info.addressDetail.normalizedAddress)
for rate in info.baseRates:
    print(rate.jurType, rate.jurName, rate.rate)
print(info["taxSummaries"][0]["rate"])
print(info.data)
```

## API versions

The client uses v6.0 by default. Older versions return the legacy shape with `rCode` and `results`:

```python
zt = ziptax.ZipTax("YOUR_API_KEY", version="v40")
for result in zt.get("92618").results:
    print(result.geoCity, result.taxSales)
```

## Errors

Each API response code has its own exception class, and they all inherit from {class}`ziptax.ZipTaxError`. Network failures and replies that aren't JSON raise `ZipTaxError` itself.

| Code | Exception |
|---|---|
| 101 | `InvalidKey` |
| 102 | `InvalidState` |
| 103 | `InvalidCity` |
| 104 | `InvalidPostalcode` |
| 105 | `InvalidFormat` |
| 106 | `ApiError` |
| 107 | `FeatureNotEnabled` |
| 108 | `RequestLimitMet` |
| 109 | `AddressIncomplete` |
| 110 | `NoResult` |
| 111 | `InvalidHistorical` |
| 112 | `InternationalNotEnabled` |
| 113 | `ProductRulesNotEnabled` |

## Timeouts and sessions

Requests time out after 10 seconds by default. Pass `timeout` to change it, and `session` to reuse a `requests.Session`:

```python
import requests

zt = ziptax.ZipTax("YOUR_API_KEY", timeout=5, session=requests.Session())
```
