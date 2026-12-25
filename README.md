# Fincrux Python Package

Official Python client for the Fincrux API.

## Installation

Requires Python 3.10 or newer.

```bash
pip install fincrux
```

## Quick start

```python
from fincrux import Fincrux

client = Fincrux(api_key="YOUR_API_KEY")

# Company data
financials = client.get_company_financials("RELIANCE")
financials_consolidated = client.get_company_financials(
    "RELIANCE", statement_type="consolidated"
)
filings = client.get_company_filings("RELIANCE")
news = client.get_company_news("RELIANCE", page_number=1, page_size=20)
historicals = client.get_company_historicals("RELIANCE", interval="day")
actions = client.get_corporate_actions("RELIANCE")
peers = client.get_competitors("RELIANCE")

# IPOs
ipos = client.get_ipos(status=["open", "upcoming"], board="mainboard", limit=20)
ipo = client.get_ipo("swara-baby-products-limited-ipo")
ipo_gmp = client.get_ipo_gmp(status="open,upcoming")
ipo_calendar = client.get_ipo_calendar(
    from_date="2026-12-01", to_date="2026-12-31"
)

# Market institutional flows
fii = client.get_fii_activity(data_type="cash", interval="1D")
fii_fo = client.get_fii_activity(
    data_type=["index_futures", "stock_futures"],
    interval="1D",
)
dii = client.get_dii_activity(interval="1D")

# Mutual funds (Plus and Pro plans)
funds = client.get_mutual_funds(category="flexi-cap-fund", page_size=10)
filters = client.get_mutual_fund_filters()
matches = client.search_mutual_funds("parag")
fund = client.get_mutual_fund("parag-parikh-flexi-cap-fund")
nav = client.get_mutual_fund_nav("parag-parikh-flexi-cap-fund", years=1)
category = client.get_mutual_fund_category("flexi-cap-fund")
amc = client.get_mutual_fund_amc("ppfas-mutual-fund")
comparison = client.compare_mutual_funds([
    "parag-parikh-flexi-cap-fund",
    "hdfc-flexi-cap-fund",
])
comparisons = client.get_mutual_fund_comparisons()
comparison_cards = client.get_mutual_fund_comparison_cards()
```

## Company methods

### `get_company_financials`

| Arg | Required | Notes |
| --- | --- | --- |
| `company_trading_symbol` | yes | NSE trading symbol |
| `statement_type` | no | `standalone` (default) or `consolidated` |

### `get_company_filings`

Returns recent announcements and annual reports, including the original filing link, publication timestamp, and a title-derived `is_revised` flag.

| Arg | Required | Notes |
| --- | --- | --- |
| `company_trading_symbol` | yes | NSE trading symbol |
| `force_update` | no | `False` by default |

### `get_company_historicals`

| Arg | Required | Notes |
| --- | --- | --- |
| `company_trading_symbol` | yes | NSE trading symbol |
| `interval` | no | `day` (default), `1minute`, `30minute`, `week`, `month` |
| `from_date` | no | `YYYY-MM-DD` |
| `to_date` | no | `YYYY-MM-DD` |

The API caps how far back each interval can be requested:

| Interval | Earliest supported |
| --- | --- |
| `1minute` | 5 days ago |
| `30minute` | 60 days ago |
| `day` | about 3 years (2023-12-02 as of December 2026) |
| `week` | 2005-11-06 |
| `month` | 2000-01-01 |

Older dates return `400` with a `from_date` message. `30minutes` is accepted as an alias for `30minute`.

### `get_company_news`

| Arg | Required | Notes |
| --- | --- | --- |
| `company_trading_symbol` | yes | NSE trading symbol |
| `page_number` | no | `1` by default (1-100) |
| `page_size` | no | `20` by default (1-100) |

## IPO methods

IPO endpoints are available on the Pro plan. Hobby and Plus keys receive a `403` from the API.

### `get_ipos`

| Arg | Required | Notes |
| --- | --- | --- |
| `status` | no | `upcoming`, `open`, `closed`, `listed`; string or list. API default: `upcoming` |
| `board` | no | `mainboard` or `sme` |
| `limit` | no | 1–100, API default `50` |
| `offset` | no | Records to skip for pagination |

Returns the full response with `count`, `data` and the GMP disclaimer.

### `get_ipo`

| Arg | Required | Notes |
| --- | --- | --- |
| `slug` | yes | Stable IPO slug from `get_ipos` |

Returns the IPO detail, GMP history and subscription distribution.

### `get_ipo_gmp`

| Arg | Required | Notes |
| --- | --- | --- |
| `status` | no | String or list; API default `open,upcoming` |
| `board` | no | `mainboard` or `sme` |

### `get_ipo_calendar`

| Arg | Required | Notes |
| --- | --- | --- |
| `from_date` | no | `YYYY-MM-DD` |
| `to_date` | no | `YYYY-MM-DD` |

## Market methods

### `get_fii_activity`

| Arg | Required | Notes |
| --- | --- | --- |
| `data_type` | yes | `cash`, `index_futures`, `stock_futures`, `index_options`, `stock_options` (string or list) |
| `interval` | no | `1D` (default) or `1M` |
| `from_date` | no | `YYYY-MM-DD` |
| `force_update` | no | `False` by default |

### `get_dii_activity`

| Arg | Required | Notes |
| --- | --- | --- |
| `interval` | no | `1D` (default) or `1M` |
| `from_date` | no | `YYYY-MM-DD` |
| `force_update` | no | `False` by default |

## Mutual fund methods

Mutual fund endpoints are available on the **Plus** and **Pro** plans. Hobby
keys receive a `403` from the API.

### `get_mutual_funds`

Fetches the paginated direct-growth mutual fund directory. Filters are
optional.

| Arg | Required | Notes |
| --- | --- | --- |
| `q` | no | Search across fund and fund house names |
| `category` | no | Category slug, e.g. `flexi-cap-fund` |
| `amc` | no | Fund house slug or comma-separated slugs; a list is also accepted |
| `sort` | no | `name`, `return_1y`, `return_3y`, `return_5y`, `return_10y`, `ter`, `aum` or `nav` |
| `order` | no | `asc` or `desc` |
| `page` | no | Page number, 1–1000 |
| `page_size` | no | Rows per page, 1–100 |

### `get_mutual_fund_filters`

Returns categories and fund houses with eligible scheme counts. Takes no
arguments.

### `search_mutual_funds`

| Arg | Required | Notes |
| --- | --- | --- |
| `query` | yes | Fund or fund house name. Queries shorter than two characters return an empty list |

### `get_mutual_fund`

| Arg | Required | Notes |
| --- | --- | --- |
| `slug` | yes | Fund family slug, e.g. `parag-parikh-flexi-cap-fund` |

Returns plans, NAV, trailing returns, expense ratios, risk measures, SIP
outcomes, benchmark comparison, facts, managers and peers.

### `get_mutual_fund_nav`

| Arg | Required | Notes |
| --- | --- | --- |
| `slug` | yes | Fund family slug |
| `years` | no | Years of history, 1–20. Defaults to 10 |

### `get_mutual_fund_category`

| Arg | Required | Notes |
| --- | --- | --- |
| `slug` | yes | Category slug, e.g. `flexi-cap-fund` |

Returns all eligible funds in the category plus median returns and expense
ratio.

### `get_mutual_fund_amc`

| Arg | Required | Notes |
| --- | --- | --- |
| `slug` | yes | Fund house slug, e.g. `ppfas-mutual-fund` |

Returns all eligible funds from that fund house.

### `compare_mutual_funds`

| Arg | Required | Notes |
| --- | --- | --- |
| `slugs` | yes | Two to four fund family slugs as a list or comma-separated string |

Compares funds on the same dates and returns a shared chart series.

### `get_mutual_fund_comparisons`

Returns curated comparison pairs for category leaders. Takes no arguments.

### `get_mutual_fund_comparison_cards`

Returns the curated comparison pairs with fund summaries and a one-year
sparkline. Takes no arguments.

All mutual fund methods return the full API response envelope (`success`,
`results_count`, `data`).
