import unittest
from unittest.mock import patch

from fincrux import Fincrux
from fincrux.__version__ import __version__


class _FakeResponse:
    """Minimal stand-in for a requests.Response that only needs .json()."""

    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


class FincruxRequestTests(unittest.TestCase):
    def setUp(self):
        self.client = Fincrux(api_key="test-key")

    @patch("fincrux.api.requests.request")
    def test_all_companies_builds_url_and_unwraps_data(self, request):
        request.return_value = _FakeResponse(
            {"success": "true", "data": [{"symbol": "TCS"}]}
        )

        result = self.client.all_companies()

        self.assertEqual(result, [{"symbol": "TCS"}])
        args, kwargs = request.call_args
        self.assertEqual(
            args,
            (
                "GET",
                "https://api.fincrux.org/api/all_companies?api_key=test-key",
            ),
        )
        self.assertEqual(kwargs["headers"]["Accept"], "application/json")
        self.assertEqual(kwargs["headers"]["X-Fincrux-Version"], __version__)
        self.assertIsNone(kwargs["params"])

    @patch("fincrux.api.requests.request")
    def test_search_company_formats_query_into_path(self, request):
        request.return_value = _FakeResponse(
            {"search_results": [{"symbol": "INFY"}]}
        )

        result = self.client.search_company("infosys")

        self.assertEqual(result, [{"symbol": "INFY"}])
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/search/infosys?api_key=test-key",
        )

    @patch("fincrux.api.requests.request")
    def test_get_company_financials_normalises_statement_type(self, request):
        payload = {"success": "true", "data": {"revenue": 100}}
        request.return_value = _FakeResponse(payload)

        result = self.client.get_company_financials(
            "RELIANCE", statement_type="Consolidated"
        )

        self.assertEqual(result, payload)
        self.assertEqual(
            request.call_args.kwargs["params"],
            {"statement_type": "consolidated"},
        )

    def test_get_company_financials_rejects_invalid_statement_type(self):
        with self.assertRaisesRegex(ValueError, "Invalid statement_type"):
            self.client.get_company_financials(
                "RELIANCE", statement_type="audited"
            )

    @patch("fincrux.api.requests.request")
    def test_history_omits_none_dates_and_unwraps_data(self, request):
        request.return_value = _FakeResponse(
            {"success": "true", "data": [{"close": 100.5}]}
        )

        result = self.client.get_company_historicals("RELIANCE")

        self.assertEqual(result, [{"close": 100.5}])
        self.assertEqual(request.call_args.kwargs["params"], {"interval": "day"})

    @patch("fincrux.api.requests.request")
    def test_history_raises_api_message_on_failure(self, request):
        request.return_value = _FakeResponse(
            {"success": "false", "message": "invalid symbol"}
        )

        with self.assertRaisesRegex(ValueError, "invalid symbol"):
            self.client.get_company_historicals("NOPE")

    @patch("fincrux.api.requests.request")
    def test_history_accepts_30minute(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": []})

        self.client.get_company_historicals("RELIANCE", interval="30minute")

        self.assertEqual(
            request.call_args.kwargs["params"], {"interval": "30minute"}
        )

    @patch("fincrux.api.requests.request")
    def test_history_maps_legacy_30minutes_alias(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": []})

        self.client.get_company_historicals("RELIANCE", interval="30minutes")

        self.assertEqual(
            request.call_args.kwargs["params"], {"interval": "30minute"}
        )

    def test_history_rejects_unknown_interval(self):
        with self.assertRaisesRegex(ValueError, "Invalid interval"):
            self.client.get_company_historicals("RELIANCE", interval="hourly")

    @patch("fincrux.api.requests.request")
    def test_get_fii_activity_normalises_types_and_dates(self, request):
        request.return_value = _FakeResponse(
            {"success": "true", "data": {"cash": []}}
        )

        result = self.client.get_fii_activity(
            ["Cash", "index_futures"], from_date="2026-11-01"
        )

        self.assertEqual(result, {"cash": []})
        self.assertEqual(
            request.call_args.kwargs["params"],
            {
                "data_type": "cash,index_futures",
                "interval": "1D",
                "from": "2026-11-01",
                "force_update": "false",
            },
        )

    def test_get_fii_activity_rejects_unknown_type(self):
        with self.assertRaisesRegex(ValueError, "Invalid data_type: gold"):
            self.client.get_fii_activity("cash,gold")

    @patch("fincrux.api.requests.request")
    def test_get_dii_activity_returns_rows(self, request):
        rows = [{"date": "2026-11-25", "net": 123.4}]
        request.return_value = _FakeResponse({"success": "true", "data": rows})

        self.assertEqual(self.client.get_dii_activity(), rows)

    @patch("fincrux.api.requests.request")
    def test_get_ipos_normalises_filters(self, request):
        request.return_value = _FakeResponse(
            {"success": "true", "count": 1, "data": [{"slug": "test-ipo"}]}
        )

        result = self.client.get_ipos(
            status=["Open", "upcoming"],
            board="SME",
            limit=20,
            offset=10,
        )

        self.assertEqual(result["count"], 1)
        self.assertEqual(
            request.call_args.kwargs["params"],
            {
                "status": "open,upcoming",
                "board": "sme",
                "limit": 20,
                "offset": 10,
            },
        )
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/ipos?api_key=test-key",
        )

    @patch("fincrux.api.requests.request")
    def test_get_ipo_uses_slug_route(self, request):
        request.return_value = _FakeResponse(
            {"success": "true", "data": {"slug": "test-ipo"}}
        )

        result = self.client.get_ipo("test-ipo")

        self.assertEqual(result["data"]["slug"], "test-ipo")
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/ipos/test-ipo?api_key=test-key",
        )

    @patch("fincrux.api.requests.request")
    def test_get_ipo_gmp_and_calendar_build_query_params(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": []})

        self.client.get_ipo_gmp(status="open,upcoming", board="mainboard")
        self.assertEqual(
            request.call_args.kwargs["params"],
            {"status": "open,upcoming", "board": "mainboard"},
        )

        self.client.get_ipo_calendar(
            from_date="2026-12-01", to_date="2026-12-31"
        )
        self.assertEqual(
            request.call_args.kwargs["params"],
            {"from": "2026-12-01", "to": "2026-12-31"},
        )

    def test_ipo_filters_reject_invalid_values(self):
        with self.assertRaisesRegex(ValueError, "Invalid IPO status"):
            self.client.get_ipos(status="soon")
        with self.assertRaisesRegex(ValueError, "Invalid board"):
            self.client.get_ipos(board="nasdaq")
        with self.assertRaisesRegex(ValueError, "limit must be between"):
            self.client.get_ipos(limit=500)
        with self.assertRaisesRegex(ValueError, "from_date must use"):
            self.client.get_ipo_calendar(from_date="01-12-2026")

    def test_missing_api_key_raises_before_request(self):
        with self.assertRaisesRegex(ValueError, "API key is not set"):
            Fincrux(api_key="").all_companies()


class FincruxMutualFundTests(unittest.TestCase):
    def setUp(self):
        self.client = Fincrux(api_key="test-key")

    @patch("fincrux.api.requests.request")
    def test_get_mutual_funds_builds_filters_and_returns_response(
        self, request
    ):
        payload = {
            "success": "true",
            "results_count": 1,
            "data": {"results": [{"slug": "hdfc-flexi-cap-fund"}]},
        }
        request.return_value = _FakeResponse(payload)

        result = self.client.get_mutual_funds(
            q="hdfc",
            category="Flexi-Cap-Fund",
            amc=["ppfas-mutual-fund", "hdfc-mutual-fund"],
            sort="Return_3Y",
            order="DESC",
            page=2,
            page_size=25,
        )

        self.assertEqual(result, payload)
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/?api_key=test-key",
        )
        self.assertEqual(
            request.call_args.kwargs["params"],
            {
                "q": "hdfc",
                "category": "flexi-cap-fund",
                "amc": "ppfas-mutual-fund,hdfc-mutual-fund",
                "sort": "return_3y",
                "order": "desc",
                "page": 2,
                "page_size": 25,
            },
        )

    @patch("fincrux.api.requests.request")
    def test_get_mutual_funds_omits_unset_filters(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": {}})

        self.client.get_mutual_funds()

        self.assertIsNone(request.call_args.kwargs["params"])

    def test_get_mutual_funds_rejects_invalid_filters(self):
        with self.assertRaisesRegex(ValueError, "Invalid sort"):
            self.client.get_mutual_funds(sort="sharpe")
        with self.assertRaisesRegex(ValueError, "Invalid order"):
            self.client.get_mutual_funds(order="up")
        with self.assertRaisesRegex(ValueError, "page must be between"):
            self.client.get_mutual_funds(page=0)
        with self.assertRaisesRegex(ValueError, "page_size must be between"):
            self.client.get_mutual_funds(page_size=101)
        with self.assertRaisesRegex(ValueError, "Invalid category slug"):
            self.client.get_mutual_funds(category="not a slug")
        with self.assertRaisesRegex(ValueError, "Invalid amc slug"):
            self.client.get_mutual_funds(amc="bad_slug")

    @patch("fincrux.api.requests.request")
    def test_filters_and_search_routes(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": {}})

        self.client.get_mutual_fund_filters()
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/filters?api_key=test-key",
        )
        self.assertIsNone(request.call_args.kwargs["params"])

        self.client.search_mutual_funds(" parag ")
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/search?api_key=test-key",
        )
        self.assertEqual(request.call_args.kwargs["params"], {"q": "parag"})

    def test_search_mutual_funds_rejects_empty_query(self):
        with self.assertRaisesRegex(ValueError, "query is required"):
            self.client.search_mutual_funds("   ")

    @patch("fincrux.api.requests.request")
    def test_detail_nav_category_and_amc_routes(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": {}})

        self.client.get_mutual_fund("parag-parikh-flexi-cap-fund")
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/"
            "parag-parikh-flexi-cap-fund?api_key=test-key",
        )
        self.assertIsNone(request.call_args.kwargs["params"])

        self.client.get_mutual_fund_nav(
            "parag-parikh-flexi-cap-fund", years=5
        )
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/"
            "parag-parikh-flexi-cap-fund/nav?api_key=test-key",
        )
        self.assertEqual(request.call_args.kwargs["params"], {"years": 5})

        self.client.get_mutual_fund_nav("parag-parikh-flexi-cap-fund")
        self.assertEqual(request.call_args.kwargs["params"], {"years": 10})

        self.client.get_mutual_fund_category("flexi-cap-fund")
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/category/"
            "flexi-cap-fund?api_key=test-key",
        )

        self.client.get_mutual_fund_amc("ppfas-mutual-fund")
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/amc/"
            "ppfas-mutual-fund?api_key=test-key",
        )

    def test_mutual_fund_slugs_and_nav_years_are_validated(self):
        with self.assertRaisesRegex(ValueError, "fund slug is required"):
            self.client.get_mutual_fund("")
        with self.assertRaisesRegex(ValueError, "Invalid fund slug"):
            self.client.get_mutual_fund("Bad Slug")
        with self.assertRaisesRegex(ValueError, "Invalid category slug"):
            self.client.get_mutual_fund_category("bad_slug")
        with self.assertRaisesRegex(ValueError, "Invalid amc slug"):
            self.client.get_mutual_fund_amc("bad_slug")
        with self.assertRaisesRegex(ValueError, "years must be between 1 and 20"):
            self.client.get_mutual_fund_nav(
                "parag-parikh-flexi-cap-fund", years=21
            )

    @patch("fincrux.api.requests.request")
    def test_compare_mutual_funds_accepts_list_and_string(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": {}})

        self.client.compare_mutual_funds(
            ["parag-parikh-flexi-cap-fund", "hdfc-flexi-cap-fund"]
        )
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/compare?api_key=test-key",
        )
        self.assertEqual(
            request.call_args.kwargs["params"],
            {
                "slugs": "parag-parikh-flexi-cap-fund,hdfc-flexi-cap-fund",
            },
        )

        self.client.compare_mutual_funds(
            "PARAG-PARIKH-FLEXI-CAP-FUND, hdfc-flexi-cap-fund, "
            "icici-prudential-bluechip-fund"
        )
        self.assertEqual(
            request.call_args.kwargs["params"],
            {
                "slugs": "parag-parikh-flexi-cap-fund,hdfc-flexi-cap-fund,"
                "icici-prudential-bluechip-fund",
            },
        )

    def test_compare_mutual_funds_validates_slug_count(self):
        with self.assertRaisesRegex(ValueError, "between 2 and 4"):
            self.client.compare_mutual_funds(["one-fund"])
        with self.assertRaisesRegex(ValueError, "between 2 and 4"):
            self.client.compare_mutual_funds(
                ["one-fund", "two-fund", "three-fund", "four-fund", "five-fund"]
            )
        with self.assertRaisesRegex(ValueError, "Invalid fund slug"):
            self.client.compare_mutual_funds(["one-fund", "bad_slug"])
        with self.assertRaisesRegex(ValueError, "must be a list"):
            self.client.compare_mutual_funds(None)

    @patch("fincrux.api.requests.request")
    def test_curated_comparison_routes(self, request):
        request.return_value = _FakeResponse({"success": "true", "data": {}})

        self.client.get_mutual_fund_comparisons()
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/comparisons"
            "?api_key=test-key",
        )
        self.assertIsNone(request.call_args.kwargs["params"])

        self.client.get_mutual_fund_comparison_cards()
        self.assertEqual(
            request.call_args[0][1],
            "https://api.fincrux.org/api/mutual-funds/comparisons/cards"
            "?api_key=test-key",
        )
        self.assertIsNone(request.call_args.kwargs["params"])


if __name__ == "__main__":
    unittest.main()
