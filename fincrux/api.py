import logging
import platform
from datetime import date

import requests

from .__version__ import __url__, __version__

log = logging.getLogger(__name__)


class Fincrux:
    _default_root_uri = "https://api.fincrux.org"
    _default_login_uri = "https://fincrux.org/api/auth/login"

    VALID_INTERVALS = {"1minute", "30minute", "day", "week", "month"}
    # 0.3.0 and earlier validated the 30-minute interval as "30minutes", a
    # spelling the API rejects. Accept it and send the canonical value.
    INTERVAL_ALIASES = {"30minutes": "30minute"}
    VALID_MARKET_INTERVALS = {"1D", "1M"}
    VALID_STATEMENT_TYPES = {"standalone", "consolidated"}
    VALID_FII_DATA_TYPES = {
        "index_futures",
        "stock_futures",
        "index_options",
        "stock_options",
        "cash",
    }
    VALID_IPO_STATUSES = {"upcoming", "open", "closed", "listed"}
    VALID_IPO_BOARDS = {"mainboard", "sme"}

    _routes = {
        "company.all": "/api/all_companies",
        "company.search": "/api/search/{query}",
        "company.financials": "/api/financials/{company_trading_symbol}",
        "company.filings": "/api/filings/{company_trading_symbol}",
        "company.news": "/api/news/{company_trading_symbol}",
        "company.historicals": "/api/historicals/{company_trading_symbol}",
        "company.corporate_actions": "/api/corporate-actions/{company_trading_symbol}",
        "company.competitors": "/api/competitors/{company_trading_symbol}",
        "market.fii": "/api/market/fii",
        "market.dii": "/api/market/dii",
        "ipo.list": "/api/ipos",
        "ipo.detail": "/api/ipos/{slug}",
        "ipo.gmp": "/api/ipos/gmp",
        "ipo.calendar": "/api/ipos/calendar",
    }

    def __init__(self, api_key, root=None):
        """
        Initializes the Fincrux class with the provided API key.
        """
        self.root = root or self._default_root_uri
        self.api_key = api_key

    def all_companies(self):
        """
        Fetches a list of all companies from the Fincrux API.

        Returns:
            list: A list of company data in JSON format.
        """
        return self._get("company.all")["data"]

    def search_company(self, query: str):
        """
        Searches for companies by name.

        Args:
            query (str): The name of the company to search for.

        Returns:
            list: A list of company data in JSON format.
        """
        return self._get("company.search", url_args={"query": query})[
            "search_results"
        ]

    def get_company_financials(
        self,
        company_trading_symbol: str,
        statement_type: str = "standalone",
    ):
        """
        Fetches financials for the specified company from the Fincrux API.

        Args:
            company_trading_symbol (str): The trading symbol of the company.
            statement_type (str): ``standalone`` (default) or ``consolidated``.

        Returns:
            dict: The financial data for the company in JSON format.
        """
        statement_type = str(statement_type).strip().lower()
        if statement_type not in self.VALID_STATEMENT_TYPES:
            raise ValueError(
                "Invalid statement_type. Choose from: "
                f"{sorted(self.VALID_STATEMENT_TYPES)}"
            )
        return self._get(
            "company.financials",
            url_args={"company_trading_symbol": company_trading_symbol},
            params={"statement_type": statement_type},
        )

    def get_company_filings(
        self,
        company_trading_symbol: str,
        force_update: bool = False,
    ):
        """
        Fetches recent announcements and annual reports for the specified company.

        Args:
            company_trading_symbol (str): The trading symbol of the company.
            force_update (bool): Bypass cache and refresh latest data.

        Returns:
            dict: ``announcements``, ``annual_reports`` and ``fetched_at``.
        """
        response = self._get(
            "company.filings",
            url_args={"company_trading_symbol": company_trading_symbol},
            params={"force_update": str(force_update).lower()},
        )
        if response.get("success") == "true":
            return response.get("data", response)
        raise ValueError(str(response.get("message")))

    def get_company_news(
        self,
        company_trading_symbol: str,
        page_number: int = 1,
        page_size: int = 20,
    ):
        """
        Fetches recent news articles for the specified company.

        Args:
            company_trading_symbol (str): The trading symbol of the company.
            page_number (int): Page number (1-100).
            page_size (int): Records per page (1-100).

        Returns:
            dict: ``data`` plus pagination ``metadata`` and ``fetched_at``.
        """
        response = self._get(
            "company.news",
            url_args={"company_trading_symbol": company_trading_symbol},
            params={"page_number": page_number, "page_size": page_size},
        )
        if "data" in response:
            return response
        raise ValueError(str(response.get("message")))

    def get_company_historicals(
        self,
        company_trading_symbol: str,
        interval: str = "day",
        from_date: str = None,
        to_date: str = None,
    ):
        """
        Fetches historical data for the specified company from the Fincrux API.

        Args:
            company_trading_symbol (str): The trading symbol of the company.
            interval (str): One of ``1minute``, ``30minute``, ``day``,
                ``week`` or ``month``. ``30minutes`` is accepted as an alias.
            from_date (str, optional): Start date in ``YYYY-MM-DD`` format.
            to_date (str, optional): End date in ``YYYY-MM-DD`` format.

        Returns:
            list: The historical data for the company in JSON format.
        """
        interval = self.INTERVAL_ALIASES.get(interval, interval)
        if interval not in self.VALID_INTERVALS:
            raise ValueError(
                f"Invalid interval. Choose from: {sorted(self.VALID_INTERVALS)}"
            )
        response = self._get(
            "company.historicals",
            url_args={"company_trading_symbol": company_trading_symbol},
            params={
                "interval": interval,
                "from_date": from_date,
                "to_date": to_date,
            },
        )
        if response["success"] == "true":
            return response["data"]
        raise ValueError(str(response.get("message")))

    def get_corporate_actions(
        self,
        company_trading_symbol: str,
        force_update: bool = False,
    ):
        """
        Fetches corporate actions for the specified company.

        Args:
            company_trading_symbol (str): The trading symbol of the company.
            force_update (bool): Bypass cache and refresh latest data.

        Returns:
            dict | list: Corporate actions payload from the API.
        """
        response = self._get(
            "company.corporate_actions",
            url_args={"company_trading_symbol": company_trading_symbol},
            params={"force_update": str(force_update).lower()},
        )
        if response.get("success") == "true":
            return response.get("data", response)
        raise ValueError(str(response.get("message")))

    def get_competitors(
        self,
        company_trading_symbol: str,
        force_update: bool = False,
    ):
        """
        Fetches peer competitors for the specified company.

        Args:
            company_trading_symbol (str): The trading symbol of the company.
            force_update (bool): Bypass cache and refresh latest data.

        Returns:
            dict | list: Competitors payload from the API.
        """
        response = self._get(
            "company.competitors",
            url_args={"company_trading_symbol": company_trading_symbol},
            params={"force_update": str(force_update).lower()},
        )
        if response.get("success") == "true":
            return response.get("data", response)
        raise ValueError(str(response.get("message")))

    def get_ipos(
        self,
        status=None,
        board: str = None,
        limit: int = None,
        offset: int = None,
    ):
        """
        Fetches IPOs, optionally filtered by status and board.

        Args:
            status (str | list[str], optional): One or more of ``upcoming``,
                ``open``, ``closed`` and ``listed``. The API defaults to
                ``upcoming`` when omitted.
            board (str, optional): ``mainboard`` or ``sme``.
            limit (int, optional): Records to return, 1-100. API default is 50.
            offset (int, optional): Records to skip for pagination.

        Returns:
            dict: The full API response with ``count``, ``data`` and
            ``disclaimer``.
        """
        normalized_status = self._normalize_ipo_statuses(status)
        normalized_board = self._normalize_ipo_board(board)
        params = {
            "status": normalized_status,
            "board": normalized_board,
            "limit": self._validate_ipo_limit(limit),
            "offset": self._validate_ipo_offset(offset),
        }
        return self._get("ipo.list", params=params)

    def get_ipo(self, slug: str):
        """
        Fetches one IPO with its GMP history and subscription distribution.

        Args:
            slug (str): Stable IPO slug from the list endpoint.

        Returns:
            dict: The full API response with ``data``, ``gmp_history`` and
            ``disclaimer``.
        """
        if not str(slug).strip():
            raise ValueError("slug is required")
        return self._get("ipo.detail", url_args={"slug": str(slug).strip()})

    def get_ipo_gmp(
        self,
        status=None,
        board: str = None,
    ):
        """
        Fetches current GMP snapshots for IPOs.

        Args:
            status (str | list[str], optional): One or more IPO statuses.
                The API defaults to ``open,upcoming``.
            board (str, optional): ``mainboard`` or ``sme``.

        Returns:
            dict: The full API response with ``count``, ``data`` and
            ``disclaimer``.
        """
        params = {
            "status": self._normalize_ipo_statuses(status),
            "board": self._normalize_ipo_board(board),
        }
        return self._get("ipo.gmp", params=params)

    def get_ipo_calendar(
        self,
        from_date: str = None,
        to_date: str = None,
    ):
        """
        Fetches IPO bidding, allotment, refund and listing dates.

        Args:
            from_date (str, optional): Start date in ``YYYY-MM-DD`` format.
            to_date (str, optional): End date in ``YYYY-MM-DD`` format.

        Returns:
            dict: The full API response with ``count`` and ``data``.
        """
        params = {
            "from": self._validate_iso_date(from_date, "from_date"),
            "to": self._validate_iso_date(to_date, "to_date"),
        }
        return self._get("ipo.calendar", params=params)

    def _normalize_ipo_statuses(self, status):
        if status is None:
            return None
        if isinstance(status, (list, tuple, set)):
            values = [str(item).strip().lower() for item in status if item]
        else:
            values = [
                part.strip().lower()
                for part in str(status).split(",")
                if part.strip()
            ]
        if not values:
            raise ValueError("At least one IPO status is required.")
        invalid = [
            value for value in values if value not in self.VALID_IPO_STATUSES
        ]
        if invalid:
            raise ValueError(
                f"Invalid IPO status: {', '.join(invalid)}. "
                f"Accepted values: {', '.join(sorted(self.VALID_IPO_STATUSES))}"
            )
        return ",".join(dict.fromkeys(values))

    def _normalize_ipo_board(self, board):
        if board is None:
            return None
        value = str(board).strip().lower()
        if value not in self.VALID_IPO_BOARDS:
            raise ValueError(
                f"Invalid board. Choose from: {sorted(self.VALID_IPO_BOARDS)}"
            )
        return value

    @staticmethod
    def _validate_ipo_limit(limit):
        if limit is None:
            return None
        try:
            value = int(limit)
        except (TypeError, ValueError) as exc:
            raise ValueError("limit must be an integer.") from exc
        if value < 1 or value > 100:
            raise ValueError("limit must be between 1 and 100.")
        return value

    @staticmethod
    def _validate_ipo_offset(offset):
        if offset is None:
            return None
        try:
            value = int(offset)
        except (TypeError, ValueError) as exc:
            raise ValueError("offset must be an integer.") from exc
        if value < 0:
            raise ValueError("offset must be zero or greater.")
        return value

    @staticmethod
    def _validate_iso_date(value, name):
        if value is None:
            return None
        try:
            date.fromisoformat(str(value))
        except ValueError as exc:
            raise ValueError(f"{name} must use YYYY-MM-DD.") from exc
        return str(value)

    def get_fii_activity(
        self,
        data_type,
        interval: str = "1D",
        from_date: str = None,
        force_update: bool = False,
    ):
        """
        Fetches FII activity for NSE cash and F&O segments.

        Args:
            data_type (str | list[str]): One or more of
                ``index_futures``, ``stock_futures``, ``index_options``,
                ``stock_options``, ``cash``.
            interval (str): ``1D`` (daily) or ``1M`` (monthly).
            from_date (str, optional): Start date in ``YYYY-MM-DD`` format.
            force_update (bool): Bypass cache and refresh latest data.

        Returns:
            dict: Map of data_type key to FII activity rows.
        """
        if interval not in self.VALID_MARKET_INTERVALS:
            raise ValueError(
                "Invalid interval. Choose from: "
                f"{sorted(self.VALID_MARKET_INTERVALS)}"
            )

        if isinstance(data_type, (list, tuple, set)):
            types = [str(item).strip().lower() for item in data_type if item]
        else:
            types = [
                part.strip().lower()
                for part in str(data_type).split(",")
                if part.strip()
            ]

        if not types:
            raise ValueError("At least one data_type is required.")

        invalid = [item for item in types if item not in self.VALID_FII_DATA_TYPES]
        if invalid:
            raise ValueError(
                f"Invalid data_type: {', '.join(invalid)}. "
                f"Accepted values: {', '.join(sorted(self.VALID_FII_DATA_TYPES))}"
            )

        response = self._get(
            "market.fii",
            params={
                "data_type": ",".join(types),
                "interval": interval,
                "from": from_date,
                "force_update": str(force_update).lower(),
            },
        )
        if response.get("success") == "true":
            return response.get("data", {})
        raise ValueError(str(response.get("message")))

    def get_dii_activity(
        self,
        interval: str = "1D",
        from_date: str = None,
        force_update: bool = False,
    ):
        """
        Fetches DII cash-market activity.

        Args:
            interval (str): ``1D`` (daily) or ``1M`` (monthly).
            from_date (str, optional): Start date in ``YYYY-MM-DD`` format.
            force_update (bool): Bypass cache and refresh latest data.

        Returns:
            list: DII activity rows.
        """
        if interval not in self.VALID_MARKET_INTERVALS:
            raise ValueError(
                "Invalid interval. Choose from: "
                f"{sorted(self.VALID_MARKET_INTERVALS)}"
            )

        response = self._get(
            "market.dii",
            params={
                "interval": interval,
                "from": from_date,
                "force_update": str(force_update).lower(),
            },
        )
        if response.get("success") == "true":
            return response.get("data", [])
        raise ValueError(str(response.get("message")))

    def _user_agent(self):
        return (
            f"fincrux-python/{__version__} "
            f"(python/{platform.python_version()}; "
            f"{platform.system()}/{platform.release()}; "
            f"+{__url__})"
        )

    def _headers(self):
        return {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": self._user_agent(),
            "X-Fincrux-Client": "python",
            "X-Fincrux-Version": __version__,
        }

    def _clean_params(self, params):
        if not params:
            return None
        return {key: value for key, value in params.items() if value is not None}

    def _get(self, route, url_args=None, params=None, is_json=False):
        """Alias for sending a GET request."""
        return self._request(
            route, "GET", url_args=url_args, params=params, is_json=is_json
        )

    def _post(self, route, url_args=None, params=None, is_json=False, query_params=None):
        """Alias for sending a POST request."""
        return self._request(
            route,
            "POST",
            url_args=url_args,
            params=params,
            is_json=is_json,
            query_params=query_params,
        )

    def _put(self, route, url_args=None, params=None, is_json=False, query_params=None):
        """Alias for sending a PUT request."""
        return self._request(
            route,
            "PUT",
            url_args=url_args,
            params=params,
            is_json=is_json,
            query_params=query_params,
        )

    def _delete(self, route, url_args=None, params=None, is_json=False):
        """Alias for sending a DELETE request."""
        return self._request(
            route, "DELETE", url_args=url_args, params=params, is_json=is_json
        )

    def _request(
        self,
        route,
        method,
        url_args=None,
        params=None,
        is_json=False,
        query_params=None,
    ):
        """Make an HTTP request."""
        if url_args:
            uri = self._routes[route].format(**url_args)
        else:
            uri = self._routes[route]

        if not self.api_key:
            raise ValueError("API key is not set")

        url = f"{self.root}{uri}?api_key={self.api_key}"
        response = requests.request(
            method,
            url,
            headers=self._headers(),
            params=self._clean_params(params),
        )
        return response.json()
