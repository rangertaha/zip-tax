# Changelog

## [Unreleased]

## [0.1.0]

### Changed

- Dropped Python 2. Python 3.11 or newer is required.
- Requests go to API v6.0 over https by default, with the key in the `X-API-KEY` header. 0.0.1 used v20; pass `version="v40"` for the legacy `rCode` and `results` shape.
- `get` takes `address`, `lat` and `lng` as well as `postalcode`, `state` and `city`, and passes any other keyword to the API.
- Requests time out after 10 seconds by default.
- `ZipTaxError.msg` is gone; use `str(err)`.

### Deprecated

- `get(zipcode=...)`. Use `postalcode`.
- Passing the URL as the second argument of `ZipTax()`. Use `url=`.

### Added

- Exceptions for response codes 106 to 113.
- Type hints.
- `ZipTaxInfo` works with `len`, `iter`, `dict` and `.get`.

### Fixed

- `ziptax.ZipTax` is exported from the package, as the README showed.
- Response codes 104 and 105 raise `InvalidPostalcode` and `InvalidFormat`. They were created but never raised.
- A missing response field raises `AttributeError`, so `hasattr`, `copy` and `pickle` work.
- Network errors and replies that aren't JSON raise `ZipTaxError`.
- Response errors keep their message through pickle.
- Network errors no longer include the API key, plain or URL-encoded, in their message or exception chain.
- `get` rejects `lat` without `lng`, a blank address, a `key` parameter, and `postalcode` with `zipcode`.
- Whether the key is also sent as a query parameter now follows the version in the URL, so `url=` (with or without a query string) and versions like `v100` are handled.

## [0.0.1] - 2014-09-05

- Initial release.

[Unreleased]: https://github.com/rangertaha/zip-tax/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/rangertaha/zip-tax/releases/tag/v0.1.0
[0.0.1]: https://pypi.org/project/zip-tax/0.0.1/
