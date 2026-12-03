
import unittest

from agents.task_router import TaskRouter


class TestTaskRouter(unittest.TestCase):

    def setUp(self):
        self.router = TaskRouter()

    def test_research_task(self):
        self.assertEqual(
            self.router.route("Research latest Python features"),
            "research",
        )

    def test_web_search_task(self):
        self.assertEqual(
            self.router.route("Search the web for Python tutorials"),
            "research",
        )

    def test_search_for_task(self):
        self.assertEqual(
            self.router.route(
                "Search for the latest artificial intelligence developments"
            ),
            "research",
        )

    def test_latest_developments_task(self):
        self.assertEqual(
            self.router.route("Latest developments in artificial intelligence"),
            "research",
        )

    def test_current_ai_news_task(self):
        self.assertEqual(
            self.router.route("Current AI news"),
            "research",
        )

    def test_developments_in_task(self):
        self.assertEqual(
            self.router.route("Developments in artificial intelligence"),
            "research",
        )

    def test_sources_request_task(self):
        self.assertEqual(
            self.router.route("Give me sources about artificial intelligence"),
            "research",
        )

    def test_lookup_task(self):
        self.assertEqual(
            self.router.route("Look up Python documentation"),
            "research",
        )

    def test_latest_news_task(self):
        self.assertEqual(
            self.router.route("Latest news about AI"),
            "research",
        )

    def test_coding_task(self):
        self.assertEqual(
            self.router.route("Write code for a calculator"),
            "coding",
        )

    def test_debug_task(self):
        self.assertEqual(
            self.router.route("Debug this Python application"),
            "coding",
        )

    def test_implementation_task(self):
        self.assertEqual(
            self.router.route("Implement a login function"),
            "coding",
        )

    def test_python_code_task(self):
        self.assertEqual(
            self.router.route("Python code for sorting"),
            "coding",
        )

    def test_analysis_task(self):
        self.assertEqual(
            self.router.route("Analyze this dataset"),
            "analysis",
        )

    def test_compare_task(self):
        self.assertEqual(
            self.router.route("Compare Python and JavaScript"),
            "analysis",
        )

    def test_evaluation_task(self):
        self.assertEqual(
            self.router.route("Evaluate these model responses"),
            "analysis",
        )

    def test_general_task(self):
        self.assertEqual(
            self.router.route("Hello JARVIS"),
            "general",
        )

    def test_task_is_case_insensitive(self):
        self.assertEqual(
            self.router.route("RESEARCH Python"),
            "research",
        )

    def test_empty_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.router.route("")

    def test_whitespace_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.router.route("   ")

    def test_non_string_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.router.route(123)

    def test_task_over_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.router.route("A" * 10001)

    def test_roman_urdu_research_karo(self):
        self.assertEqual(self.router.route("research karo AI developments"), "research")

    def test_roman_urdu_search_karo(self):
        self.assertEqual(self.router.route("search karo Python tutorials"), "research")

    def test_roman_urdu_latest_news(self):
        self.assertEqual(self.router.route("latest AI news batao"), "research")

    def test_roman_urdu_maloomat_dhoondo(self):
        self.assertEqual(self.router.route("maloomat dhoondo AI ke bare mein"), "research")

    def test_roman_urdu_code_banao(self):
        self.assertEqual(self.router.route("Python code banao"), "coding")

    def test_roman_urdu_bug_fix(self):
        self.assertEqual(self.router.route("bug fix karo is code mein"), "coding")

    def test_roman_urdu_function_likho(self):
        self.assertEqual(self.router.route("function likho Python mein"), "coding")

    def test_roman_urdu_analysis(self):
        self.assertEqual(self.router.route("muqabla karo Python aur JavaScript ka"), "analysis")



if __name__ == "__main__":
    unittest.main()
