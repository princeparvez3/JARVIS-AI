
import re
import ipaddress
import socket
from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Any
from urllib.parse import urljoin, urlsplit, quote
from urllib.request import (
    HTTPRedirectHandler,
    Request,
    build_opener,
    urlopen,
)
from html.parser import HTMLParser
import xml.etree.ElementTree as ET

from ddgs import DDGS


class _ArticleTextParser(HTMLParser):
    """Extract readable text while ignoring common non-content elements."""

    IGNORED_TAGS = {
        "script", "style", "noscript", "svg", "nav",
        "footer", "header", "aside", "form", "button",
        "iframe", "canvas", "template",
    }

    BLOCK_TAGS = {
        "p", "div", "article", "main", "section",
        "h1", "h2", "h3", "h4", "li", "br",
        "blockquote", "pre", "tr",
    }

    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr",
        "img", "input", "link", "meta", "param",
        "source", "track", "wbr",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.ignored_stack = []

    def handle_starttag(self, tag, attrs):
        if self.ignored_stack:
            if tag not in self.VOID_TAGS:
                self.ignored_stack.append(tag)
            return

        if tag in self.IGNORED_TAGS:
            if tag not in self.VOID_TAGS:
                self.ignored_stack.append(tag)
            return

        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.ignored_stack:
            if tag in self.ignored_stack:
                index = len(self.ignored_stack) - 1 - self.ignored_stack[::-1].index(tag)
                self.ignored_stack = self.ignored_stack[:index]
            return

        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.ignored_stack and data.strip():
            self.parts.append(data.strip())

    def get_text(self):
        return " ".join(" ".join(self.parts).split())


class _SafeRedirectHandler(HTTPRedirectHandler):
    """Validate every redirect destination before following it."""

    def __init__(self, validator, max_redirects=5):
        super().__init__()
        self.validator = validator
        self.max_redirects = max_redirects

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirect_url = urljoin(req.full_url, newurl)

        if not self.validator(redirect_url):
            raise WebSearchError(
                "Unsafe or inaccessible redirect destination."
            )

        redirect_count = getattr(req, "_jarvis_redirect_count", 0)

        if redirect_count >= self.max_redirects:
            raise WebSearchError("Maximum redirect limit exceeded.")

        new_request = super().redirect_request(
            req,
            fp,
            code,
            msg,
            headers,
            redirect_url,
        )

        if new_request is not None:
            new_request._jarvis_redirect_count = redirect_count + 1

        return new_request



class WebSearchError(RuntimeError):
    """Raised when a web search cannot be completed."""


class WebSearchTool:
    """Search using DDGS with Google News RSS as a fallback."""

    MAX_TITLE_LENGTH = 200
    NETWORK_TIMEOUT = 8
    MAX_ARTICLE_BYTES = 2_000_000
    MAX_ARTICLE_CHARS = 20_000
    MAX_REDIRECTS = 5

    ARTICLE_USER_AGENT = (
        "Mozilla/5.0 (compatible; JARVIS-AI Research Assistant/1.0)"
)

    BLOCKED_HOSTNAMES = {
        "localhost",
        "localhost.localdomain",
}

    RSS_URL = (
        "https://news.google.com/rss/search"
        "?q={query}&hl=en-US&gl=US&ceid=US:en"
    )

    STOP_WORDS = {
        "a", "an", "and", "are", "as", "at", "be", "by",
        "for", "from", "in", "is", "it", "of", "on", "or",
        "that", "the", "this", "to", "was", "were", "with",
        "latest", "recent", "new", "news", "information", "about",
    }

    MONTHS = {
        "january": 1,
        "february": 2,
        "march": 3,
        "april": 4,
        "may": 5,
        "june": 6,
        "july": 7,
        "august": 8,
        "september": 9,
        "october": 10,
        "november": 11,
        "december": 12,
    }

    @staticmethod
    def _prepare_search_query(query: str) -> str:
        """Remove response instructions and retain searchable keywords."""

        cleaned = query.strip()

        prefixes = (
            "search the web for ",
            "search web for ",
            "search for ",
            "find information about ",
            "look up ",
            "research ",
            "search ",
        )

        lowered = cleaned.lower()

        for prefix in prefixes:
            if lowered.startswith(prefix):
                cleaned = cleaned[len(prefix):].strip()
                break

        instruction_markers = (
            "return ",
            "do not invent ",
            "don't invent ",
            "reply in ",
            "respond in ",
            "answer in ",
            "with title ",
            "with titles ",
            "include the ",
            "include ",
        )

        lowered = cleaned.lower()

        positions = [
            lowered.find(marker)
            for marker in instruction_markers
            if lowered.find(marker) > 0
        ]

        if positions:
            cleaned = cleaned[:min(positions)].strip()

        return cleaned.rstrip(" .,!?:;")

    @classmethod
    def _query_terms(cls, query: str) -> set[str]:
        """Extract meaningful topic terms from a search query."""

        words = re.findall(r"[a-z0-9]+", query.lower())

        return {
            word
            for word in words
            if word not in cls.STOP_WORDS
            and not word.isdigit()
            and len(word) > 1
        }

    @classmethod
    def _query_date_intent(
        cls,
        query: str,
    ) -> tuple[int | None, int | None]:
        """Extract an explicitly requested month and/or year."""

        lowered = query.lower()

        month = None
        year = None

        for name, number in cls.MONTHS.items():
            if re.search(rf"\b{re.escape(name)}\b", lowered):
                month = number
                break

        year_match = re.search(r"\b20\d{2}\b", lowered)

        if year_match:
            year = int(year_match.group())

        return month, year

    @classmethod
    def _relevance_score(
        cls,
        query: str,
        result: dict[str, str],
    ) -> int:
        """Calculate a deterministic relevance score."""

        terms = cls._query_terms(query)

        if not terms:
            return 0

        title = result.get("title", "").lower()
        snippet = result.get("snippet", "").lower()

        title_words = set(re.findall(r"[a-z0-9]+", title))
        snippet_words = set(re.findall(r"[a-z0-9]+", snippet))

        title_matches = terms.intersection(title_words)
        snippet_matches = terms.intersection(snippet_words)

        score = 0

        score += len(title_matches) * 10
        score += len(snippet_matches - title_matches) * 3

        requested_month, requested_year = cls._query_date_intent(
            query
        )

        published = result.get("published", "")

        if published and (requested_month or requested_year):
            try:
                published_date = datetime.fromisoformat(
                    published.replace("Z", "+00:00")
                )

                if (
                    requested_year is not None
                    and published_date.year == requested_year
                ):
                    score += 5

                if (
                    requested_month is not None
                    and published_date.month == requested_month
                ):
                    score += 8

            except (TypeError, ValueError, OverflowError):
                pass

        return score

    @classmethod

    def _rank_results(
        cls,
        query: str,
        results: list[dict[str, str]],
    ) -> list[dict[str, str]]:
        """Rank results by relevance while preserving stable tie order."""

        indexed_results = list(enumerate(results))

        ranked = sorted(
            indexed_results,
            key=lambda entry: (
                -cls._relevance_score(query, entry[1]),
                entry[0],
            ),
        )

        return [result for _, result in ranked]

    @classmethod
    def _filter_irrelevant_results(
        cls,
        query: str,
        results: list[dict[str, str]],
    ) -> list[dict[str, str]]:
        """Filter results with no topical overlap for multi-word queries."""

        terms = cls._query_terms(query)

        # Single-term searches can be broad; preserve their results.
        if len(terms) < 2:
            return results

        relevant_results = []

        for result in results:
            title = result.get("title", "")
            snippet = result.get("snippet", "")

            searchable_text = f"{title} {snippet}".lower()
            result_terms = set(
                re.findall(r"[a-z0-9]+", searchable_text)
            )

            if terms.intersection(result_terms):
                relevant_results.append(result)

        return relevant_results

    def search(
        self,
        query: str,
        max_results: int = 5,
        region: str = "wt-wt",
        safesearch: str = "moderate",
        timelimit: str | None = None,
        backend: str = "auto",
    ) -> list[dict[str, str]]:
        """Search with DDGS first, then fall back to Google News RSS."""

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query must be a non-empty string.")

        if (
            not isinstance(max_results, int)
            or isinstance(max_results, bool)
            or not 1 <= max_results <= 10
        ):
            raise ValueError("max_results must be an integer between 1 and 10.")

        if safesearch not in {"on", "moderate", "off"}:
            raise ValueError(
                "safesearch must be 'on', 'moderate', or 'off'."
            )

        if not isinstance(region, str) or not region.strip():
            raise ValueError("region must be a non-empty string.")

        search_query = self._prepare_search_query(query)

        if not search_query:
            raise ValueError(
                "Search query must contain searchable keywords."
            )

        # First attempt: DDGS search.
        try:
            raw_results = DDGS().text(
                search_query,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
                max_results=max_results,
                backend=backend,
            )

            normalized = self._normalize_results(
                raw_results,
                max_results,
            )

            if normalized:
                ranked = self._rank_results(search_query, normalized)
                filtered = self._filter_irrelevant_results(
                    search_query,
                    ranked,
                )

                if filtered:
                    return filtered[:max_results]

        except Exception:
            pass

        # Fallback: Google News RSS.
        try:
            rss_results = self._search_google_news(
                search_query,
                max_results,
            )

            normalized = self._normalize_results(
                rss_results,
                max_results,
            )

            if normalized:
                ranked = self._rank_results(search_query, normalized)
                filtered = self._filter_irrelevant_results(
                    search_query,
                    ranked,
                )

                if filtered:
                    return filtered[:max_results]

                # Google News RSS often provides short or sparse metadata.
                # If its titles/snippets do not expose query terms, retain
                # the ranked RSS results rather than discarding all sources.
                # The ResearchAgent still treats snippets as limited evidence.
                return ranked[:max_results]

        except Exception as exc:
            raise WebSearchError(
                "Both DDGS and Google News RSS searches failed. "
                f"Fallback error: {type(exc).__name__}: {exc}"
            ) from exc

        raise WebSearchError(
            "No valid search results were returned by DDGS "
            "or Google News RSS."
        )

    @classmethod
    def _is_safe_article_url(cls, url: str) -> bool:
        """Reject malformed URLs and private or reserved network targets."""

        if not isinstance(url, str) or not url.strip():
            return False

        try:
            parsed = urlsplit(url.strip())

            if parsed.scheme.lower() not in {"http", "https"}:
                return False

            if not parsed.hostname or parsed.username or parsed.password:
                return False

            hostname = parsed.hostname.lower().rstrip(".")

            if hostname in cls.BLOCKED_HOSTNAMES:
                return False

            try:
                addresses = {
                    item[4][0]
                    for item in socket.getaddrinfo(
                        hostname,
                        parsed.port or (443 if parsed.scheme == "https" else 80),
                        type=socket.SOCK_STREAM,
                    )
                }
            except (OSError, ValueError):
                return False

            if not addresses:
                return False

            for address in addresses:
                ip = ipaddress.ip_address(address)

                if (
                    not ip.is_global
                    or ip.is_private
                    or ip.is_loopback
                    or ip.is_link_local
                    or ip.is_reserved
                    or ip.is_multicast
                ):
                    return False

            return True

        except (TypeError, ValueError, OSError):
            return False



    def _fetch_article_html(self, url: str) -> tuple[str, str]:
        """Fetch a bounded HTML response after URL and redirect checks."""

        if not self._is_safe_article_url(url):
            raise WebSearchError("Article URL failed safety validation.")

        redirect_handler = _SafeRedirectHandler(
            validator=self._is_safe_article_url,
            max_redirects=self.MAX_REDIRECTS,
        )

        opener = build_opener(redirect_handler)

        request = Request(
            url,
            headers={
                "User-Agent": self.ARTICLE_USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
            },
        )

        try:
            with opener.open(
                request,
                timeout=self.NETWORK_TIMEOUT,
            ) as response:
                final_url = response.geturl()

                if not self._is_safe_article_url(final_url):
                    raise WebSearchError(
                        "Final article URL failed safety validation."
                    )

                content_type = response.headers.get(
                    "Content-Type",
                    "",
                ).lower()

                if (
                    "text/html" not in content_type
                    and "application/xhtml+xml" not in content_type
                ):
                    raise WebSearchError(
                        "URL did not return an HTML document."
                    )

                content_length = response.headers.get("Content-Length")

                if content_length:
                    try:
                        if int(content_length) > self.MAX_ARTICLE_BYTES:
                            raise WebSearchError(
                                "Article exceeds the download size limit."
                            )
                    except ValueError:
                        pass

                raw_content = response.read(
                    self.MAX_ARTICLE_BYTES + 1
                )

                if len(raw_content) > self.MAX_ARTICLE_BYTES:
                    raise WebSearchError(
                        "Article exceeds the download size limit."
                    )

                charset = response.headers.get_content_charset() or "utf-8"

                try:
                    html = raw_content.decode(
                        charset,
                        errors="replace",
                    )
                except LookupError:
                    html = raw_content.decode(
                        "utf-8",
                        errors="replace",
                    )

                return html, final_url

        except WebSearchError:
            raise
        except Exception as exc:
            raise WebSearchError(
                f"Article download failed: {type(exc).__name__}: {exc}"
            ) from exc



    def extract_article(self, url: str) -> dict[str, Any]:
        """Extract article text and page-declared metadata."""

        result = {
            "requested_url": url,
            "final_url": "",
            "status": "failed",
            "content": "",
            "content_length": 0,
            "error": "",
            "metadata": {
                "page_title": "",
                "canonical_url": "",
                "page_publisher": "",
                "page_published": "",
                "author": "",
            },
        }

        try:
            html, final_url = self._fetch_article_html(url)

            class ArticleMetadataParser(HTMLParser):
                def __init__(self):
                    super().__init__()
                    self.metadata = {
                        "page_title": "",
                        "canonical_url": "",
                        "page_publisher": "",
                        "page_published": "",
                        "author": "",
                    }
                    self.in_title = False
                    self.title_parts = []

                def handle_starttag(self, tag, attrs):
                    attributes = dict(attrs)
                    tag = tag.lower()

                    if tag == "title":
                        self.in_title = True

                    elif tag == "meta":
                        name = (
                            attributes.get("property")
                            or attributes.get("name")
                            or ""
                        ).lower()

                        value = attributes.get("content", "").strip()

                        mapping = {
                            "og:title": "page_title",
                            "twitter:title": "page_title",
                            "og:site_name": "page_publisher",
                            "article:published_time": "page_published",
                            "datepublished": "page_published",
                            "author": "author",
                            "article:author": "author",
                        }

                        key = mapping.get(name)

                        if key and value and not self.metadata[key]:
                            self.metadata[key] = value[:500]

                    elif tag == "link":
                        rel = attributes.get("rel", "").lower()
                        href = attributes.get("href", "").strip()

                        if (
                            "canonical" in rel.split()
                            and href
                            and not self.metadata["canonical_url"]
                        ):
                            parsed = urlsplit(href)

                            if (
                                parsed.scheme in {"http", "https"}
                                and parsed.hostname
                                and not parsed.username
                                and not parsed.password
                            ):
                                self.metadata["canonical_url"] = href[:2000]

                def handle_endtag(self, tag):
                    if tag.lower() == "title":
                        self.in_title = False

                def handle_data(self, data):
                    if self.in_title:
                        self.title_parts.append(data)

                def get_metadata(self):
                    title = " ".join(
                        part.strip()
                        for part in self.title_parts
                        if part.strip()
                    )

                    if title and not self.metadata["page_title"]:
                        self.metadata["page_title"] = title[:500]

                    return self.metadata

            metadata_parser = ArticleMetadataParser()
            metadata_parser.feed(html)
            metadata_parser.close()
            metadata = metadata_parser.get_metadata()

            parser = _ArticleTextParser()
            parser.feed(html)
            parser.close()

            content = parser.get_text()
            content = content[:self.MAX_ARTICLE_CHARS]

            result.update({
                "final_url": final_url,
                "metadata": metadata,
            })

            if not content.strip():
                result["error"] = "No readable article text was extracted."
                return result

            result.update({
                "status": "extracted",
                "content": content,
                "content_length": len(content),
            })

            return result

        except WebSearchError as exc:
            result["error"] = str(exc)
            return result

        except Exception as exc:
            result["error"] = (
                f"Article extraction failed: {type(exc).__name__}: {exc}"
            )
            return result


    def _resolve_article_url(self, url: str) -> str:
        """Try to resolve a Google News redirect to its destination."""

        try:
            parsed = urlsplit(url)

            if (
                parsed.scheme not in {"http", "https"}
                or parsed.hostname not in {
                    "news.google.com",
                    "www.news.google.com",
                }
            ):
                return url

            request = Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 JARVIS-AI Research Assistant"
                },
            )

            with urlopen(
                request,
                timeout=self.NETWORK_TIMEOUT,
            ) as response:
                final_url = response.geturl()

            final_parsed = urlsplit(final_url)

            if (
                final_parsed.scheme in {"http", "https"}
                and final_parsed.hostname
                and final_parsed.hostname not in {
                    "news.google.com",
                    "www.news.google.com",
                }
            ):
                return final_url

        except Exception:
            pass

        return url

    @staticmethod
    def _clean_html(value: str) -> str:
        """Remove HTML markup and normalize whitespace."""

        cleaned = re.sub(
            r"<[^>]*>",
            " ",
            unescape(value),
        )

        return " ".join(cleaned.split())

    @staticmethod
    def _parse_publication_date(value: Any) -> str:
        """Convert supported publication dates to ISO 8601."""

        if not value:
            return ""

        if isinstance(value, datetime):
            try:
                return value.isoformat()
            except (TypeError, ValueError, OverflowError):
                return ""

        if not isinstance(value, str):
            return ""

        value = value.strip()

        if not value:
            return ""

        try:
            return parsedate_to_datetime(value).isoformat()
        except (TypeError, ValueError, OverflowError):
            pass

        try:
            normalized = value.replace("Z", "+00:00")
            return datetime.fromisoformat(normalized).isoformat()
        except (TypeError, ValueError, OverflowError):
            return ""

    @staticmethod
    def _extract_date_from_snippet(snippet: str) -> str:
        """Extract an explicitly stated date from the start of a snippet."""

        if not isinstance(snippet, str) or not snippet.strip():
            return ""

        snippet = WebSearchTool._clean_html(snippet)

        date_pattern = (
            r"^(?P<date>"
            r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
            r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
            r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
            r"Dec(?:ember)?)\s+\d{1,2},\s+\d{4}"
            r"|\d{4}-\d{2}-\d{2}"
            r")"
            r"(?=\s*(?:[┬╖ΓÇó|ΓÇôΓÇö-]|\s))"
        )

        match = re.match(
            date_pattern,
            snippet,
            re.IGNORECASE,
        )

        if not match:
            return ""

        date_text = match.group("date")

        for date_format in (
            "%b %d, %Y",
            "%B %d, %Y",
            "%Y-%m-%d",
        ):
            try:
                return datetime.strptime(
                    date_text,
                    date_format,
                ).isoformat()
            except ValueError:
                continue

        return ""

    @staticmethod
    def _publisher_from_url(url: str) -> str:
        """Extract a conservative publisher label from a URL hostname."""

        try:
            hostname = urlsplit(url).hostname

            if not hostname:
                return ""

            hostname = hostname.lower()

            known_prefixes = ("www.", "m.", "amp.")

            for prefix in known_prefixes:
                if hostname.startswith(prefix):
                    hostname = hostname[len(prefix):]

            if hostname == "news.google.com":
                return "Google News"

            return hostname

        except (TypeError, ValueError):
            return ""

    def _search_google_news(
        self,
        query: str,
        max_results: int,
    ) -> list[dict[str, str]]:
        """Fetch and parse Google News RSS results."""

        encoded_query = quote(query)
        url = self.RSS_URL.format(query=encoded_query)

        request = Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 JARVIS-AI Research Assistant"
            },
        )

        with urlopen(
            request,
            timeout=20,
        ) as response:
            xml_data = response.read()

        root = ET.fromstring(xml_data)
        items = root.findall("./channel/item")

        results = []

        for item in items:
            title = item.findtext("title", default="").strip()
            link = item.findtext("link", default="").strip()
            description = item.findtext("description", default="").strip()
            pub_date = item.findtext("pubDate", default="").strip()

            source_element = item.find("source")

            source_name = (
                source_element.text.strip()
                if source_element is not None and source_element.text
                else ""
            )

            if not title or not link:
                continue

            snippet = self._clean_html(description)

            if not snippet and source_name:
                snippet = f"Published by {source_name}."

            resolved_url = self._resolve_article_url(link)

            results.append(
                {
                    "title": title,
                    "href": resolved_url,
                    "body": snippet,
                    "publisher": source_name,
                    "published": self._parse_publication_date(pub_date),
                }
            )

            if len(results) >= max_results:
                break

        return results

    def _normalize_results(
        self,
        raw_results: Any,
        max_results: int,
    ) -> list[dict[str, str]]:
        """Validate and normalize results from any provider."""

        normalized_results: list[dict[str, str]] = []
        seen_urls: set[tuple[str, str, str, str]] = set()

        for item in raw_results or []:
            if not isinstance(item, dict):
                continue

            title = item.get("title")
            url = item.get("href") or item.get("url") or ""
            snippet = item.get("body") or item.get("snippet") or ""

            if not isinstance(title, str):
                continue

            title = self._clean_html(title)

            if not title or len(title) > self.MAX_TITLE_LENGTH:
                continue

            if not isinstance(url, str):
                continue

            url = url.strip()

            try:
                parsed_url = urlsplit(url)
            except ValueError:
                continue

            if (
                parsed_url.scheme.lower() not in {"http", "https"}
                or not parsed_url.netloc
                or not parsed_url.hostname
            ):
                continue

            normalized_url = (
                parsed_url.scheme.lower(),
                parsed_url.netloc.lower(),
                parsed_url.path.rstrip("/") or "/",
                parsed_url.query,
            )

            if normalized_url in seen_urls:
                continue

            seen_urls.add(normalized_url)

            publisher = item.get("publisher", "")
            published = item.get("published") or item.get("date") or ""

            cleaned_snippet = (
                self._clean_html(snippet)
                if isinstance(snippet, str)
                else ""
            )

            parsed_date = self._parse_publication_date(published)

            if not parsed_date:
                parsed_date = self._extract_date_from_snippet(
                    cleaned_snippet
                )

            if not isinstance(publisher, str):
                publisher = ""

            publisher = publisher.strip()

            if not publisher:
                publisher = self._publisher_from_url(url)

            normalized_results.append(
                {
                    "title": title,
                    "url": url,
                    "snippet": cleaned_snippet,
                    "publisher": publisher,
                    "published": parsed_date,
                }
            )

            if len(normalized_results) >= max_results:
                break

        return normalized_results


if __name__ == "__main__":
    tool = WebSearchTool()
    print("WebSearchTool initialized successfully.")
