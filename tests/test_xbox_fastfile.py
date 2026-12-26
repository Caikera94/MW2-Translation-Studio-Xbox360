# -*- coding: utf-8 -*-
"""Testes do motor dos FastFiles do MW2 de Xbox 360 (xbox_fastfile.py), da adaptação PS3 -> Xbox 360 e dos vídeos traduzidos.

Rodar:  python -m unittest discover -s tests -v
Os testes com arquivos reais usam a pasta do jogo 'COD MODERN WARFARE 2' ao lado do projeto (ou a variável
XBOX_FF_DIR) e são pulados se ela não existir. Nada é gravado na pasta do jogo."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import xbox_fastfile as X  # noqa: E402

FF_DIR = os.environ.get("XBOX_FF_DIR") or os.path.join(os.path.dirname(ROOT), "COD MODERN WARFARE 2")


def _ff(name):
    path = os.path.join(FF_DIR, name + ".ff")
    if not os.path.isfile(path):
        raise unittest.SkipTest(f"{path} não encontrado")
    with open(path, "rb") as f:
        return f.read()


def _strings(ff_bytes):
    return {s["key"]: s["text"] for s in X.Zone(X.decompress_ff_bytes(ff_bytes)[1]).read_strings()}


class TestHelpers(unittest.TestCase):
    def test_alias_roundtrip(self):
        for off in (0, 1, 0x12345, 0x0FFFFFFE):
            v = X.make_alias(off)
            self.assertTrue(X.is_alias(v))
            self.assertEqual(X.alias_offset(v), off)
        self.assertEqual(X.make_alias(0x1665A8), 0x301665A9)   # bloco 3 no Xbox 360 (4 no PS3)

    def test_subset_exact(self):
        idx, got = X._subset_exact([5, 7, 11, 3], 10)
        self.assertEqual(got, 10)
        self.assertEqual(sum([5, 7, 11, 3][i] for i in idx), 10)

    def test_str_escape(self):
        txt = 'Linha 1\nDiga "oi" \\ fim'
        self.assertEqual(X.str_value_to_game_text(X.escape_str_value(txt)), txt)

    def test_other_files_are_refused(self):
        for data in (b"IWff0100" + bytes(100), b"IWffs100" + bytes(100), b"nada"):
            with self.assertRaises(X.XboxFastFileError):
                X.parse_ff_header(data)


class TestAdaptation(unittest.TestCase):
    def setUp(self):
        try:
            import studio_common
        except Exception as e:  # tkinter ausente etc.
            raise unittest.SkipTest(str(e))
        self.c = studio_common

    def test_sony_buttons_become_xbox_buttons(self):
        for old, new in (("Aperte R1 para atirar e L1 para mirar.", "Aperte RT para atirar e LT para mirar."),
                         ("Use o botão X ou o botão Quadrado.", "Use o botão A ou o botão X."),
                         ("Lance com R2.", "Lance com RB."), ("Troféus da PSN", "Conquistas da Xbox LIVE")):
            self.assertEqual(self.c.adapt_pt_for_xbox("English text.", old)[0], new)

    def test_xbox_text_is_left_alone(self):
        self.assertEqual(self.c.adapt_pt_for_xbox("Press \x01.", "Aperte \x01."), (None, None))

    def test_param_becomes_glyph(self):
        new, _ = self.c.adapt_pt_for_xbox("Press \x01 to select.", "Aperte ^3&&1^7 para selecionar.")
        self.assertEqual(new, "Aperte \x01 para selecionar.")

    def test_sony_term_is_reported(self):
        self.assertTrue(any("Termo do PS3" in i for i in self.c.tag_issues("Click melee.", "Aperte R3.")))
        self.assertEqual(self.c.tag_issues("Press \x13.", "Aperte \x13."), [])

    def test_translated_videos_are_bink(self):
        self.assertEqual(list(self.c.VIDEO_FILES), ["legal.bik", "intro_credits_load.bik"])
        for name in self.c.VIDEO_FILES:
            path = os.path.join(ROOT, name)
            if os.path.isfile(path):
                self.assertTrue(self.c.is_bink_video(path), name)
        self.assertFalse(self.c.is_bink_video(os.path.abspath(__file__)))


class TestRealFiles(unittest.TestCase):
    def test_header(self):
        data = _ff("code_post_gfx")
        hdr = X.parse_ff_header(data)
        self.assertEqual((hdr.version, hdr.file_size), (0x10D, len(data)))

    def test_multiplayer_is_refused(self):
        with self.assertRaises(X.XboxFastFileError):
            X.patch_ff_bytes(_ff("common_mp"), {"A": "b"})

    def test_no_change_is_identical(self):
        data = _ff("code_post_gfx")
        out, _rep = X.patch_ff_bytes(data, {}, level=1)
        self.assertEqual(X.decompress_ff_bytes(data)[1], X.decompress_ff_bytes(out)[1])

    def test_translate_code_post_gfx(self):
        tr = {"MENU_RESUMEGAME": "Continuar Jogo (texto bem mais longo que o original para ir ao espaço extra)",
              "MENU_OPTIONS": "Opções"}
        out, rep = X.patch_ff_bytes(_ff("code_post_gfx"), tr, level=1)   # a função reabre e confere a zone gerada
        self.assertEqual(X.parse_ff_header(out).file_size, len(out))
        self.assertEqual(rep["translated"], 2)
        self.assertGreaterEqual(rep["tail"], 1)   # o texto longo vai para o espaço extra
        self.assertEqual(_strings(out)["MENU_OPTIONS"], "Opções")
        self.assertIn(tr["MENU_RESUMEGAME"].encode("cp1252"), bytes(X.decompress_ff_bytes(out)[1]))

    def test_common_subtitles_follow_translation(self):
        key = "VIDSUBTITLES_AF_CAVES_VIDEO11"
        pt = "^2MacTavish: ^7Temos uma UMP boa. Eles têm mil. (frase bem maior para testar o espaço extra)"
        out, rep = X.patch_ff_bytes(_ff("common"), {key: pt}, level=1)
        self.assertGreater(rep["table_redirected"], 0)
        rows = X.Zone(X.decompress_ff_bytes(out)[1]).read_video_subtitles_table()
        self.assertEqual(len(rows), 176)

    def test_byte_ff_before_the_texts(self):
        # no favela há um byte 0xFF logo antes do grupo de textos: ele não pode ser confundido com o começo da entrada
        z = X.Zone(X.decompress_ff_bytes(_ff("favela"))[1])
        self.assertFalse([s["key"] for s in z.read_strings() if s["text"].startswith("\xff")])


if __name__ == "__main__":
    unittest.main()
