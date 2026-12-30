import unittest

from notebooks.stylesheet import Stylesheet, differences


class StylesheetTest(unittest.TestCase):
    def test_splits_selector_lists_and_lets_later_rules_win(self):
        sheet = Stylesheet(".a, .b { color: red } .a { color: blue }")
        self.assertEqual(sheet.rules, {".a": {"color": "blue"}, ".b": {"color": "red"}})

    def test_ignores_punctuation_inside_strings_and_urls(self):
        sheet = Stylesheet(".a::before { content: \"};{\"; background: url('data:image/svg+xml;a,b{}') }")
        self.assertEqual(sheet.rules[".a::before"]["content"], '"};{"')
        self.assertIn("svg+xml;a,b{}", sheet.rules[".a::before"]["background"])

    def test_keeps_commas_inside_functions_in_one_selector(self):
        self.assertEqual(list(Stylesheet(".a:not(.b, .c) { color: red }").rules), [".a:not(.b, .c)"])

    def test_separates_rules_in_media_queries(self):
        sheet = Stylesheet("@media print { .a { color: red } } .a { color: blue } @font-face { src: x }")
        self.assertEqual(sheet.rules, {"@media print .a": {"color": "red"}, ".a": {"color": "blue"}})

    def test_treats_both_pseudo_element_spellings_alike(self):
        self.assertEqual(list(Stylesheet(".a:after{color:red}").rules), [".a::after"])

    def test_skips_comments_and_statements(self):
        self.assertEqual(Stylesheet('@charset "UTF-8"; /* .x { } */ .a { color: red }').rules, {".a": {"color": "red"}})

    def test_reports_differences_per_property(self):
        before, after = Stylesheet(".a{color:red;top:0}"), Stylesheet(".a{color:blue;top:0}.b{left:0}")
        expected = [(".a", "color", "red", "blue"), (".b", "left", None, "0")]
        self.assertEqual(list(differences(before, after)), expected)

    def test_a_negated_selector_that_repeats_its_base_is_not_a_difference(self):
        before = Stylesheet('.a::before{color:red}.a:not([data-label])::before{color:red;content:"A"}')
        after = Stylesheet('.a::before{color:red}.a:not([data-label])::before{content:"A"}')
        self.assertEqual(list(differences(before, after)), [])


if __name__ == "__main__":
    unittest.main()
