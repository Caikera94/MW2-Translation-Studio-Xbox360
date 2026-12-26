# -*- coding: utf-8 -*-
"""Ícones de botão do Xbox 360 (0x01-0x1F) na tradução automática. Não usa a internet: a IA é simulada."""
import glob
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from studio_common import CR_BUTTON_GLYPH_RE  # noqa: E402
from studio_translate import *  # noqa: E402,F401,F403
import studio_translate  # noqa: E402

Mixin = next(c for n, c in vars(studio_translate).items()
             if isinstance(c, type) and hasattr(c, "translate_batch_chunk_preserving_tokens"))


class Fake(Mixin):
    sorted_glossary = []

    def __init__(self, deepl):
        self.deepl = deepl
        self.sent = []

    def _is_deepl_selected(self):
        return self.deepl

    def _translate_via_deepl_api(self, texts_list, context=None):
        for t in texts_list:
            ET.fromstring(f"<r>{t}</r>")  # o DeepL recusa o que não for XML válido
        if CR_BUTTON_GLYPH_RE.search(context or ""):
            raise AssertionError("ícone no contexto")
        self.sent += texts_list
        return list(texts_list)

    def _google_translate_resilient(self, text):
        if CR_BUTTON_GLYPH_RE.search(text):
            raise AssertionError("ícone enviado ao Google")
        self.sent.append(text)
        return text


class IconesNaTraducao(unittest.TestCase):
    CASOS = ("\x01 Join Game", "Press \x01 to unlock the door.", "Cancel \x02", "\x03 Toggle Thermal",
             "Hold ^3\x05^7 to shoot.", "PAGE UP    \x14", "Press \x02 or \x03 to continue & wait", "\x01", "\x04 Back\\n\x01 Go")

    def test_icone_volta_no_lugar(self):
        for deepl in (True, False):
            for en in self.CASOS:
                with self.subTest(deepl=deepl, en=en):
                    out = Fake(deepl).translate_preserving_cod_tokens(en)
                    self.assertEqual(out, en)

    def test_icone_inicial_nao_vai_para_a_ia(self):
        f = Fake(True)
        f.translate_preserving_cod_tokens("\x01 Join Game")
        self.assertEqual(f.sent, ["Join Game"])

    def test_textos_reais_com_icone(self):
        pat = re.compile(r'LANG_ENGLISH\s+"((?:[^"\\]|\\.)*)"')
        reais = set()
        for p in glob.glob(os.path.join(BASE, "translation", "exported", "str", "*", "*.str")):
            with open(p, encoding="utf-8", errors="replace", newline="") as f:
                reais |= {t for t in pat.findall(f.read()) if CR_BUTTON_GLYPH_RE.search(t)}
        if not reais:
            self.skipTest("textos do jogo não extraídos")
        for deepl in (True, False):
            for en in sorted(reais):
                with self.subTest(deepl=deepl, en=en):
                    out = Fake(deepl).translate_preserving_cod_tokens(en)
                    self.assertEqual(CR_BUTTON_GLYPH_RE.findall(out), CR_BUTTON_GLYPH_RE.findall(en))
                    self.assertIsNone(re.search("[\ue000-\uf8ff]", out))


if __name__ == "__main__":
    unittest.main()
