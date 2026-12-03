
import unittest
from unittest.mock import MagicMock, patch

from tools.web_search import WebSearchError, WebSearchTool


class TestWebSearchTool(unittest.TestCase):

    def setUp(self):
        self.search_tool = WebSearchTool()

    @patch("tools.web_search.DDGS")
    def test_successful_search(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            {
                "title": "Python Official Website",
                "href": "https://www.python.org/",
                "body": "Python programming language.",
            }
        ]

        results = self.search_tool.search("Python programming")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Python Official Website")
        self.assertEqual(results[0]["url"], "https://www.python.org/")
        self.assertEqual(
            results[0]["snippet"],
            "Python programming language.",
        )

    @patch("tools.web_search.DDGS")
    def test_url_field_fallback(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            {
                "title": "Example",
                "url": "https://example.com",
                "snippet": "Example website.",
            }
        ]

        results = self.search_tool.search("Example")

        self.assertEqual(results[0]["url"], "https://example.com")
        self.assertEqual(results[0]["snippet"], "Example website.")

    @patch("tools.web_search.DDGS")
    def test_invalid_results_are_skipped(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            "invalid item",
            {"title": "Unsafe URL", "href": "javascript:alert(1)"},
            {
                "title": "Valid",
                "href": "https://example.com",
                "body": "Valid result.",
            },
        ]

        results = self.search_tool.search("Example")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Valid")

    @patch("tools.web_search.DDGS")
    def test_result_limit_is_respected(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            {
                "title": f"Result {index}",
                "href": f"https://example.com/{index}",
                "body": "Test result.",
            }
            for index in range(5)
        ]

        results = self.search_tool.search("Example", max_results=2)

        self.assertEqual(len(results), 2)

    def test_empty_query_is_rejected(self):
        with self.assertRaises(ValueError):
            self.search_tool.search("")

    def test_whitespace_query_is_rejected(self):
        with self.assertRaises(ValueError):
            self.search_tool.search("   ")

    def test_invalid_result_limit_is_rejected(self):
        for value in (0, 11, -1, True, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.search_tool.search("Example", max_results=value)

    def test_invalid_safesearch_is_rejected(self):
        with self.assertRaises(ValueError):
            self.search_tool.search("Example", safesearch="invalid")

    def test_empty_region_is_rejected(self):
        with self.assertRaises(ValueError):
            self.search_tool.search("Example", region=" ")

    @patch("tools.web_search.DDGS")
    def test_search_error_is_wrapped(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.side_effect = RuntimeError(
            "Network unavailable"
        )

        with patch.object(
            self.search_tool,
            "_search_google_news",
            side_effect=RuntimeError("RSS unavailable"),
        ):
            with self.assertRaises(WebSearchError):
                self.search_tool.search("Example")

    @patch("tools.web_search.DDGS")
    def test_google_news_fallback(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.side_effect = RuntimeError(
            "DDGS unavailable"
        )

        with patch.object(
            self.search_tool,
            "_search_google_news",
            return_value=[
                {
                    "title": "AI Development 2026",
                    "href": "https://example.com/ai-2026",
                    "body": "Latest AI development.",
                }
            ],
        ) as mock_rss:
            results = self.search_tool.search("AI developments")

        mock_rss.assert_called_once_with("AI developments", 5)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "AI Development 2026")
        self.assertEqual(
            results[0]["url"],
            "https://example.com/ai-2026",
        )

    # Query cleaning tests

    def test_search_prompt_is_cleaned(self):
        query = (
            "Search for the latest artificial intelligence developments "
            "in November 2026. Return 5 sources with title, publisher, "
            "publication date, URL and snippet. Do not invent missing "
            "metadata. Reply in Roman Urdu."
        )

        result = self.search_tool._prepare_search_query(query)

        self.assertEqual(
            result,
            "the latest artificial intelligence developments in November 2026",
        )

    def test_search_query_without_instructions_is_preserved(self):
        query = "AI developments"

        result = self.search_tool._prepare_search_query(query)

        self.assertEqual(result, query)

    def test_search_query_removes_language_instruction(self):
        query = "Search for Python tutorials. Reply in Roman Urdu."

        result = self.search_tool._prepare_search_query(query)

        self.assertEqual(result, "Python tutorials")

    @patch("tools.web_search.DDGS")
    def test_google_news_receives_cleaned_search_query(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.side_effect = RuntimeError(
            "DDGS unavailable"
        )

        original_query = (
            "Search for the latest artificial intelligence developments "
            "in November 2026. Return 5 sources with title and URL. "
            "Reply in Roman Urdu."
        )

        expected_query = (
            "the latest artificial intelligence developments in November 2026"
        )

        rss_results = [
            {
                "title": "AI Research",
                "href": "https://example.com/ai-research",
                "body": "Latest AI research.",
                "publisher": "Example News",
            }
        ]

        with patch.object(
            self.search_tool,
            "_search_google_news",
            return_value=rss_results,
        ) as mock_rss:
            results = self.search_tool.search(
                original_query,
                max_results=5,
            )

        mock_rss.assert_called_once_with(expected_query, 5)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "AI Research")

    @patch("tools.web_search.DDGS")
    def test_empty_titles_are_skipped(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            {
                "title": "   ",
                "href": "https://example.com/empty",
            },
            {
                "title": "Valid Title",
                "href": "https://example.com/valid",
            },
        ]

        results = self.search_tool.search("Example")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Valid Title")

    @patch("tools.web_search.DDGS")
    def test_excessively_long_titles_are_skipped(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            {
                "title": "Combined search result " * 20,
                "href": "https://example.com/combined",
            },
            {
                "title": "Python Documentation",
                "href": "https://docs.python.org/",
            },
        ]

        results = self.search_tool.search("Python")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Python Documentation")

    @patch("tools.web_search.DDGS")
    def test_invalid_http_urls_are_skipped(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            {
                "title": "Missing Host",
                "href": "https://",
            },
            {
                "title": "Invalid Scheme",
                "href": "ftp://example.com/file",
            },
            {
                "title": "Valid Website",
                "href": "https://example.com/",
            },
        ]

        results = self.search_tool.search("Example")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Valid Website")

    @patch("tools.web_search.DDGS")
    def test_invalid_snippet_becomes_empty_string(self, mock_ddgs):
        mock_client = MagicMock()
        mock_ddgs.return_value = mock_client

        mock_client.text.return_value = [
            {
                "title": "Example",
                "href": "https://example.com/",
                "body": 12345,
            }
        ]

        results = self.search_tool.search("Example")

        self.assertEqual(results[0]["snippet"], "")

    def test_publication_date_is_parsed(self):
        result = self.search_tool._parse_publication_date(
            "Sun, 15 Nov 2026 12:30:00 GMT"
        )

        self.assertEqual(
            result,
            "2026-11-15T12:30:00+00:00",
        )

    def test_invalid_publication_date_returns_empty(self):
        result = self.search_tool._parse_publication_date(
            "invalid date"
        )

        self.assertEqual(result, "")

    def test_normalization_preserves_publisher_and_date(self):
        results = self.search_tool._normalize_results(
            [
                {
                    "title": "AI Research",
                    "href": "https://example.com/ai",
                    "body": "Research snippet.",
                    "publisher": "Example News",
                    "published": "2026-11-15T12:30:00+00:00",
                }
            ],
            5,
        )

        self.assertEqual(results[0]["publisher"], "Example News")
        self.assertEqual(
            results[0]["published"],
            "2026-11-15T12:30:00+00:00",
        )

    @patch("tools.web_search.urlopen")
    def test_google_news_url_resolution(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.__enter__.return_value.geturl.return_value = (
            "https://example.com/original-article"
        )
        mock_urlopen.return_value = mock_response

        result = self.search_tool._resolve_article_url(
            "https://news.google.com/rss/articles/example"
        )

        self.assertEqual(
            result,
            "https://example.com/original-article",
        )

    @patch("tools.web_search.urlopen")
    def test_google_news_url_resolution_failure_preserves_url(
        self,
        mock_urlopen,
    ):
        mock_urlopen.side_effect = RuntimeError("Network unavailable")

        original_url = (
            "https://news.google.com/rss/articles/example"
        )

        result = self.search_tool._resolve_article_url(original_url)

        self.assertEqual(result, original_url)

    # Metadata improvement tests

    def test_duplicate_urls_are_removed(self):
        results = self.search_tool._normalize_results(
            [
                {
                    "title": "AI Research",
                    "href": "https://example.com/research",
                    "body": "First result.",
                },
                {
                    "title": "AI Research Duplicate",
                    "href": "https://example.com/research/",
                    "body": "Duplicate result.",
                },
            ],
            5,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "AI Research")

    def test_date_is_extracted_from_snippet(self):
        result = self.search_tool._extract_date_from_snippet(
            "Nov 3, 2026 · AI news and developments."
        )

        self.assertEqual(
            result,
            "2026-11-03T00:00:00",
        )

    def test_full_month_date_is_extracted_from_snippet(self):
        result = self.search_tool._extract_date_from_snippet(
            "November 3, 2026 · Latest AI developments."
        )

        self.assertEqual(
            result,
            "2026-11-03T00:00:00",
        )

    def test_relative_date_is_not_invented(self):
        result = self.search_tool._extract_date_from_snippet(
            "1 day ago · Artificial Intelligence News."
        )

        self.assertEqual(result, "")

    def test_date_is_extracted_during_result_normalization(self):
        results = self.search_tool._normalize_results(
            [
                {
                    "title": "AI News November 2026",
                    "href": "https://example.com/ai-news",
                    "body": "Nov 3, 2026 · Latest AI developments.",
                }
            ],
            5,
        )

        self.assertEqual(
            results[0]["published"],
            "2026-11-03T00:00:00",
        )

    def test_publisher_is_extracted_from_url_when_missing(self):
        results = self.search_tool._normalize_results(
            [
                {
                    "title": "AI Research",
                    "href": "https://www.example.com/research",
                    "body": "Research snippet.",
                }
            ],
            5,
        )

        self.assertEqual(results[0]["publisher"], "example.com")

    def test_iso_publication_date_is_preserved(self):
        results = self.search_tool._normalize_results(
            [
                {
                    "title": "AI Research",
                    "href": "https://example.com/research",
                    "date": "2026-11-15T12:30:00+00:00",
                }
            ],
            5,
        )

        self.assertEqual(
            results[0]["published"],
            "2026-11-15T12:30:00+00:00",
        )

    def test_invalid_publication_date_from_result_becomes_empty(self):
        results = self.search_tool._normalize_results(
            [
                {
                    "title": "AI Research",
                    "href": "https://example.com/research",
                    "published": "not-a-real-date",
                }
            ],
            5,
        )

        self.assertEqual(results[0]["published"], "")

    def test_html_title_and_snippet_are_cleaned(self):
        results = self.search_tool._normalize_results(
            [
                {
                    "title": "<b>AI Research</b>",
                    "href": "https://example.com/research",
                    "body": "<p>Latest &amp; important research.</p>",
                }
            ],
            5,
        )

        self.assertEqual(results[0]["title"], "AI Research")
        self.assertEqual(
            results[0]["snippet"],
            "Latest & important research.",
        )


    # Relevance ranking tests

    def test_relevant_results_are_ranked_first(self):
        results = [
            {
                "title": "Cooking Recipes",
                "snippet": "Easy meals and food ideas.",
                "published": "",
            },
            {
                "title": "Artificial Intelligence Research",
                "snippet": "New developments in machine learning.",
                "published": "",
            },
        ]

        ranked = self.search_tool._rank_results(
            "artificial intelligence research",
            results,
        )

        self.assertEqual(
            ranked[0]["title"],
            "Artificial Intelligence Research",
        )

    def test_requested_month_and_year_receive_priority(self):
        results = [
            {
                "title": "Artificial Intelligence Research",
                "snippet": "Research and technology updates.",
                "published": "2026-08-15T00:00:00",
            },
            {
                "title": "Artificial Intelligence Research",
                "snippet": "Research and technology updates.",
                "published": "2026-11-15T00:00:00",
            },
        ]

        ranked = self.search_tool._rank_results(
            "latest artificial intelligence developments in November 2026",
            results,
        )

        self.assertEqual(
            ranked[0]["published"],
            "2026-11-15T00:00:00",
        )

    def test_equal_scores_preserve_original_order(self):
        results = [
            {
                "title": "Artificial Intelligence Research",
                "snippet": "AI research updates.",
                "published": "",
            },
            {
                "title": "Artificial Intelligence Research",
                "snippet": "AI research updates.",
                "published": "",
            },
        ]

        ranked = self.search_tool._rank_results(
            "artificial intelligence research",
            results,
        )

        self.assertEqual(ranked, results)


    # Article extraction tests

    def test_article_parser_extracts_readable_text(self):
        from tools.web_search import _ArticleTextParser

        html = """
        <html>
            <head><title>Example</title></head>
            <body>
                <nav>Navigation menu</nav>
                <article>
                    <h1>Artificial Intelligence</h1>
                    <p>AI research is progressing.</p>
                    <script>ignore_this_script()</script>
                </article>
                <footer>Footer content</footer>
            </body>
        </html>
        """

        parser = _ArticleTextParser()
        parser.feed(html)
        parser.close()

        content = parser.get_text()

        self.assertIn("Artificial Intelligence", content)
        self.assertIn("AI research is progressing.", content)
        self.assertNotIn("Navigation menu", content)
        self.assertNotIn("ignore_this_script", content)
        self.assertNotIn("Footer content", content)

    def test_unsafe_article_urls_are_rejected(self):
        unsafe_urls = [
            "file:///etc/passwd",
            "ftp://example.com/article",
            "http://localhost/article",
            "http://127.0.0.1/article",
            "http://192.168.1.1/article",
            "https://user:password@example.com/article",
        ]

        for url in unsafe_urls:
            with self.subTest(url=url):
                self.assertFalse(
                    self.search_tool._is_safe_article_url(url)
                )

    def test_article_extraction_returns_extracted_content(self):
        html = """
        <html>
            <body>
                <article>
                    <h1>AI Research</h1>
                    <p>Research article content.</p>
                </article>
            </body>
        </html>
        """

        with patch.object(
            self.search_tool,
            "_fetch_article_html",
            return_value=(
                html,
                "https://example.com/article",
            ),
        ):
            result = self.search_tool.extract_article(
                "https://example.com/article"
            )

        self.assertEqual(result["status"], "extracted")
        self.assertIn("Research article content.", result["content"])
        self.assertEqual(result["content_length"], len(result["content"]))
        self.assertEqual(
            result["final_url"],
            "https://example.com/article",
        )


    def test_article_extraction_captures_page_metadata(self):
        html = """
        <html>
            <head>
                <title>AI Research Article</title>
                <meta property="og:title" content="AI Research">
                <meta property="og:site_name" content="Example News">
                <meta property="article:published_time"
                      content="2026-11-20T10:00:00Z">
                <meta name="author" content="Research Team">
                <link rel="canonical"
                      href="https://example.com/original-article">
            </head>
            <body>
                <article>
                    <h1>AI Research</h1>
                    <p>Research article content.</p>
                </article>
            </body>
        </html>
        """

        with patch.object(
            self.search_tool,
            "_fetch_article_html",
            return_value=(
                html,
                "https://example.com/article",
            ),
        ):
            result = self.search_tool.extract_article(
                "https://example.com/article"
            )

        self.assertEqual(result["status"], "extracted")
        self.assertEqual(
            result["metadata"]["page_title"],
            "AI Research",
        )
        self.assertEqual(
            result["metadata"]["page_publisher"],
            "Example News",
        )
        self.assertEqual(
            result["metadata"]["page_published"],
            "2026-11-20T10:00:00Z",
        )
        self.assertEqual(
            result["metadata"]["author"],
            "Research Team",
        )
        self.assertEqual(
            result["metadata"]["canonical_url"],
            "https://example.com/original-article",
        )


    def test_article_extraction_failure_is_reported(self):
        with patch.object(
            self.search_tool,
            "_fetch_article_html",
            side_effect=WebSearchError("Network unavailable"),
        ):
            result = self.search_tool.extract_article(
                "https://example.com/article"
            )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["content"], "")
        self.assertIn("Network unavailable", result["error"])

    def test_article_download_rejects_non_html_content_type(self):
        from unittest.mock import MagicMock, patch
        from tools.web_search import WebSearchError

        response = MagicMock()
        response.geturl.return_value = "https://example.com/article"
        response.headers.get.return_value = "application/pdf"

        with patch.object(
            self.search_tool,
            "_is_safe_article_url",
            return_value=True,
        ), patch(
            "tools.web_search.build_opener"
        ) as mock_build_opener:

            mock_build_opener.return_value.open.return_value.__enter__.return_value = response

            with self.assertRaises(WebSearchError):
                self.search_tool._fetch_article_html(
                    "https://example.com/article"
                )

    def test_article_download_rejects_oversized_content(self):
        from unittest.mock import MagicMock, patch
        from tools.web_search import WebSearchError

        response = MagicMock()
        response.geturl.return_value = "https://example.com/article"
        response.headers.get.side_effect = lambda key, default=None: {
            "Content-Type": "text/html",
            "Content-Length": str(
                self.search_tool.MAX_ARTICLE_BYTES + 1
            ),
        }.get(key, default)

        with patch.object(
            self.search_tool,
            "_is_safe_article_url",
            return_value=True,
        ), patch(
            "tools.web_search.build_opener"
        ) as mock_build_opener:

            mock_build_opener.return_value.open.return_value.__enter__.return_value = response

            with self.assertRaises(WebSearchError):
                self.search_tool._fetch_article_html(
                    "https://example.com/article"
                )
    def test_redirect_handler_rejects_unsafe_destination(self):
        from unittest.mock import MagicMock
        from urllib.request import Request
        from tools.web_search import (
            _SafeRedirectHandler,
            WebSearchError,
        )

        handler = _SafeRedirectHandler(
            validator=lambda url: False,
            max_redirects=5,
        )

        request = Request("https://example.com/article")

        with self.assertRaisesRegex(
            WebSearchError,
            "Unsafe or inaccessible redirect",
        ):
            handler.redirect_request(
                request,
                MagicMock(),
                302,
                "Found",
                {},
                "http://127.0.0.1/private",
            )

    def test_redirect_handler_enforces_maximum_redirects(self):
        from unittest.mock import MagicMock
        from urllib.request import Request
        from tools.web_search import (
            _SafeRedirectHandler,
            WebSearchError,
        )

        handler = _SafeRedirectHandler(
            validator=lambda url: True,
            max_redirects=2,
        )

        request = Request("https://example.com/article")
        request._jarvis_redirect_count = 2

        with self.assertRaisesRegex(
            WebSearchError,
            "Maximum redirect limit exceeded",
        ):
            handler.redirect_request(
                request,
                MagicMock(),
                302,
                "Found",
                {},
                "https://example.com/next",
            )


if __name__ == "__main__":
    unittest.main()
