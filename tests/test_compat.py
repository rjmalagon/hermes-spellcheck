import os
import unittest

from lt import DEFAULT_ENDPOINT, normalize, resolve_endpoint


class EndpointResolutionTests(unittest.TestCase):
    def test_explicit_endpoint_wins(self):
        url, source, error = resolve_endpoint("http" + "://lt.invalid/v2/check")
        self.assertEqual(source, "--endpoint")
        self.assertEqual(url, "http" + "://lt.invalid/v2/check")
        self.assertEqual(error, "")

    def test_url_ends_with_check(self):
        self.assertTrue(DEFAULT_ENDPOINT.endswith("/v2/check"))

    def test_env_never_returns_an_empty_url(self):
        old = os.environ.get("SPELLCHECK_ENDPOINT")
        os.environ["SPELLCHECK_ENDPOINT"] = "http" + "://env.invalid/v2/check"
        try:
            url, source, _ = resolve_endpoint(None)
            self.assertTrue(url.endswith("/v2/check"))
            self.assertIn(source, ("setting", "env"))
        finally:
            if old is None:
                os.environ.pop("SPELLCHECK_ENDPOINT", None)
            else:
                os.environ["SPELLCHECK_ENDPOINT"] = old


class Utf16OffsetTests(unittest.TestCase):
    def test_match_after_emoji_keeps_alignment(self):
        text = "Hola \U0001F389 mundo ejeplo final"
        start_cp = text.index("ejeplo")
        offset = len(text[:start_cp].encode("utf-16-le")) // 2
        payload = {"matches": [{
            "offset": offset, "length": len("ejeplo"), "message": "prueba",
            "rule": {"id": "MORFOLOGIK_RULE_ES", "issueType": "misspelling"},
            "replacements": [{"value": "ejemplo"}],
            "context": {"text": text, "offset": offset},
        }]}
        matches, dropped = normalize(text, payload)
        self.assertEqual(dropped, 0)
        self.assertEqual(len(matches), 1)
        m = matches[0]
        self.assertEqual(m["frag"], "ejeplo")
        self.assertEqual(text[m["start"]:m["end"]], "ejeplo")
        units = text.encode("utf-16-le")
        self.assertEqual(units[m["s16"] * 2:(m["e16"] * 2)].decode("utf-16-le"), "ejeplo")

    def test_plain_text_maps_one_to_one(self):
        text = "un ejmplio simple"
        start = text.index("ejmplio")
        payload = {"matches": [{
            "offset": start, "length": 7, "message": "x",
            "rule": {"id": "R", "issueType": "misspelling"},
            "replacements": [{"value": "ejemplo"}],
        }]}
        matches, _ = normalize(text, payload)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["start"], start)
