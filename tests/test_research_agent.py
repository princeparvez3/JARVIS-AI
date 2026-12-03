
import unittest
from unittest.mock import MagicMock

from agents.research_agent import ResearchAgent
from tools.web_search import WebSearchError


class TestResearchAgent(unittest.TestCase):

    def setUp(self):
        self.search_tool = MagicMock()
        self.gemini_client = MagicMock()

        self.sources = [
            {
                "title": "Python Documentation",
                "url": "https://docs.python.org/3/",
                "snippet": "Official Python documentation.",
            },
            {
                "title": "Python Tutorial",
                "url": "https://www.python.org/about/",
                "snippet": "Learn about Python.",
            },
        ]

        self.search_tool.search.return_value = self.sources
        self.gemini_client.generate_response.return_value = (
            "Python aik popular programming language hai. [1]"
        )

        self.agent = ResearchAgent(
            search_tool=self.search_tool,
            gemini_client=self.gemini_client,
        )

    def test_successful_research(self):
        result = self.agent.research("What is Python?")

        self.assertEqual(result["status"], "success")
        self.assertIn("Python", result["answer"])
        self.assertEqual(len(result["sources"]), 2)

    def test_search_receives_question_and_limit(self):
        self.agent.research("What is Python?", max_results=3)

        self.search_tool.search.assert_called_once_with(
            "What is Python?",
            max_results=3,
        )

    def test_sources_are_included_in_gemini_prompt(self):
        self.agent.research("What is Python?")

        prompt = (
            self.gemini_client.generate_response.call_args.args[0]
        )

        self.assertIn("What is Python?", prompt)
        self.assertIn("Python Documentation", prompt)
        self.assertIn("https://docs.python.org/3/", prompt)
        self.assertIn("Source [1]", prompt)

    def test_empty_question_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.research("")

    def test_whitespace_question_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.research("   ")

    def test_question_over_1000_characters_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.research("A" * 1001)

    def test_search_failure_is_handled(self):
        self.search_tool.search.side_effect = WebSearchError(
            "Network unavailable"
        )

        result = self.agent.research("What is Python?")

        self.assertEqual(result["status"], "search_failed")
        self.assertEqual(result["sources"], [])
        self.gemini_client.generate_response.assert_not_called()

    def test_no_results_are_handled(self):
        self.search_tool.search.return_value = []

        result = self.agent.research("Unknown topic")

        self.assertEqual(result["status"], "no_results")
        self.assertEqual(result["sources"], [])
        self.gemini_client.generate_response.assert_not_called()

    def test_missing_gemini_returns_fallback_report(self):
        agent = ResearchAgent(
            search_tool=self.search_tool,
            gemini_client=None,
        )

        result = agent.research("What is Python?")

        self.assertEqual(result["status"], "fallback")
        self.assertEqual(result["sources"], self.sources)
        self.assertIn("Python Documentation", result["answer"])
        self.assertIn("https://docs.python.org/3/", result["answer"])
        self.assertIn("Gemini client is not configured", result["answer"])

    def test_gemini_failure_builds_fallback_report(self):
        self.gemini_client.generate_response.side_effect = RuntimeError(
            "Gemini unavailable"
        )

        result = self.agent.research("What is Python?")

        self.assertEqual(result["status"], "fallback")
        self.assertEqual(result["sources"], self.sources)
        self.assertIn("Python Documentation", result["answer"])
        self.assertIn("Official Python documentation.", result["answer"])
        self.assertIn("Gemini unavailable", result["answer"])

    def test_empty_gemini_response_builds_fallback_report(self):
        self.gemini_client.generate_response.return_value = "   "

        result = self.agent.research("What is Python?")

        self.assertEqual(result["status"], "fallback")
        self.assertEqual(result["sources"], self.sources)
        self.assertIn("Python Documentation", result["answer"])

    def test_fallback_includes_publisher_and_publication_date(self):
        sources = [{
            "title": "AI Research Update",
            "publisher": "Example Publisher",
            "published": "2026-11-15",
            "url": "https://example.com/ai",
            "snippet": "A limited description of the research.",
        }]

        # FIX: Make the mocked search tool return these test sources.
        self.search_tool.search.return_value = sources

        self.gemini_client.generate_response.side_effect = RuntimeError(
            "Temporary failure"
        )

        result = self.agent.research("Latest AI research")

        self.assertEqual(result["status"], "fallback")
        self.assertEqual(result["sources"], sources)
        self.assertIn("Example Publisher", result["answer"])
        self.assertIn("2026-11-15", result["answer"])

    def test_fallback_labels_google_news_reference_link(self):
        sources = [{
            "title": "AI News",
            "publisher": "Example Publisher",
            "published": "2026-11-15",
            "url": "https://news.google.com/rss/articles/example",
            "snippet": "Limited search description.",
        }]

        self.search_tool.search.return_value = sources
        self.gemini_client.generate_response.side_effect = RuntimeError(
            "Temporary failure"
        )

        result = self.agent.research("Latest AI news")

        self.assertEqual(result["status"], "fallback")
        self.assertIn("Google News reference link", result["answer"])
        self.assertIn(
            "original publisher URL is not verified",
            result["answer"],
        )

    def test_fallback_handles_missing_snippets(self):
        sources = [{
            "title": "Research Title",
            "url": "https://example.com/research",
            "snippet": "",
        }]

        self.search_tool.search.return_value = sources
        self.gemini_client.generate_response.side_effect = RuntimeError(
            "Temporary failure"
        )

        result = self.agent.research("Research question")

        self.assertEqual(result["status"], "fallback")
        self.assertIn("metadata only", result["answer"])
        self.assertIn("No descriptive snippet supplied", result["answer"])

    def test_fallback_does_not_claim_full_article_verification(self):
        self.gemini_client.generate_response.side_effect = RuntimeError(
            "Gemini unavailable"
        )

        result = self.agent.research("What is Python?")

        self.assertIn("not independently verified", result["answer"])
        self.assertIn(
            "do not establish that the complete articles were read",
            result["answer"],
        )
        self.assertIn(
            "not inferred or invented facts",
            result["answer"],
        )

    # BaseAgent integration tests

    def test_execute_uses_common_agent_interface(self):
        result = self.agent.execute("What is Python?")

        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["sources"]), 2)
        self.search_tool.search.assert_called_once_with(
            "What is Python?",
            max_results=5,
        )

    def test_execute_trims_task(self):
        self.agent.execute("  What is Python?  ")

        self.search_tool.search.assert_called_once_with(
            "What is Python?",
            max_results=5,
        )

    def test_execute_rejects_non_string_task(self):
        with self.assertRaises(ValueError):
            self.agent.execute(123)

    def test_execute_rejects_task_over_research_limit(self):
        with self.assertRaises(ValueError):
            self.agent.execute("A" * 1001)

    def test_agent_name_is_research(self):
        self.assertEqual(self.agent.name, "research")


    def test_article_metadata_and_mismatches_are_preserved(self):
        self.search_tool.extract_article.return_value = {
            "status": "extracted",
            "final_url": "https://example.com/final-article",
            "content": "Research article content.",
            "metadata": {
                "page_title": "AI Research",
                "canonical_url": "https://example.com/original",
                "page_publisher": "Example News",
                "page_published": "2026-11-20",
                "author": "Research Team",
            },
            "error": "",
        }

        sources = [{
            "title": "AI Research",
            "publisher": "Different News",
            "published": "2026-11-19",
            "url": "https://example.com/article",
            "snippet": "Research snippet.",
        }]

        result = self.agent._extract_source_content(sources)
        source = result[0]

        self.assertEqual(
            source["article_final_url"],
            "https://example.com/final-article",
        )
        self.assertEqual(
            source["article_metadata"]["page_publisher"],
            "Example News",
        )
        self.assertEqual(
            source["article_metadata"]["author"],
            "Research Team",
        )
        self.assertEqual(
            source["article_metadata_mismatches"]["publisher"]
            ["search_result"],
            "Different News",
        )
        self.assertEqual(
            source["article_metadata_mismatches"]["published"]
            ["page_declared"],
            "2026-11-20",
        )



if __name__ == "__main__":
    unittest.main()
