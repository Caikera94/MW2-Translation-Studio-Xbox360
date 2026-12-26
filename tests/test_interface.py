# -*- coding: utf-8 -*-
"""Testes da interface (Abas 1 e 2) com um projeto de mentira numa pasta temporária.

Não usa a rede nem os dados do projeto. Abre a janela do Studio por alguns segundos.
Rodar: python tests/test_interface.py"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STR = 'VERSION "1"\n\n' + "".join(
    f'REFERENCE           {ref}\nLANG_ENGLISH        "{en}"\n\n'
    for ref, en in (("MENU_A", "Alpha menu"), ("MENU_B", "Bravo menu"), ("MENU_C", "Charlie menu"),
                    ("VIDSUBTITLES_1", "First line of the scene."), ("VIDSUBTITLES_2", "Second line of the scene."))
) + "ENDMARKER\n"
CSV = ("intro,1,2,First line of the scene.\nintro,3,4,Second line of the scene.\n"
       "ending,1,2,First line of the scene.\n" + "outro,5,6,A subtitle without any key in the game file.\n" * 1)
PT = {"MENU_A": "Menu alfa", "MENU_B": "Menu bravo cheio.", "MENU_C": "Menu charlie",
      "VIDSUBTITLES_1": "Primeira fala.", "VIDSUBTITLES_2": "Segunda fala."}


class InterfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="mw2studio_teste_")
        for fn in os.listdir(ROOT):
            if fn.endswith(".py"):
                shutil.copy2(os.path.join(ROOT, fn), cls.dir)
        t = os.path.join(cls.dir, "translation")
        for sub in ("exported/str/common", "exported/video", "translated/json"):
            os.makedirs(os.path.join(t, sub))
        with open(os.path.join(t, "exported/str/common/common.str"), "w", encoding="utf-8") as f:
            f.write(STR)
        with open(os.path.join(t, "exported/video/subtitles.csv"), "w", encoding="utf-8") as f:
            f.write(CSV + "x,9,9," + "Filler text. " * 12 + "\n")
        with open(os.path.join(t, "translated/json/all_strings_ptbr.json"), "w", encoding="utf-8") as f:
            json.dump(PT, f)
        with open(os.path.join(cls.dir, "mw2_xbox360_studio_config.json"), "w", encoding="utf-8") as f:
            json.dump({"game_dir": cls.dir, "api_provider": "Google Tradutor (Multi-Servidor)"}, f)
        for name in [n for n in sys.modules if n.startswith(("studio_", "mw2_dicionario", "xbox_fastfile"))]:
            del sys.modules[name]
        sys.path.insert(0, cls.dir)
        spec = importlib.util.spec_from_file_location("studio_main", os.path.join(cls.dir, "MW2 TRANSLATION STUDIO XBOX 360.py"))
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)
        import tkinter as tk
        from tkinter import messagebox
        cls.messages, cls.answer = [], [True]
        cls.patches = []
        for n in ("showinfo", "showwarning", "showerror", "askyesno", "askyesnocancel"):
            p = mock.patch.object(messagebox, n, side_effect=lambda *a, _n=n, **k: (cls.messages.append(_n), cls.answer[0])[1])
            p.start()
            cls.patches.append(p)
        cls.root = tk.Tk()
        cls.app = cls.mod.MW2TranslationStudio(cls.root)
        cls.errors = []
        cls.root.report_callback_exception = lambda *a: cls.errors.append(a)

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()
        for p in cls.patches:
            p.stop()
        sys.path.remove(cls.dir)
        import logging
        logging.shutdown()
        shutil.rmtree(cls.dir, ignore_errors=True)

    def pump(self, ms=80):
        self.root.after(ms, self.root.quit)
        self.root.mainloop()

    def setUp(self):
        a = self.app
        a.global_translations.clear()
        a.global_translations.update(PT)
        a.csv_custom_pt_map.clear()
        a.translation_meta.clear()
        a.search_var.set("")
        a.current_selection = None
        a._load_csv_file_into_memory(os.path.join(a.extracted_video_dir, "subtitles.csv"))
        a._load_strs_into_table("common", os.path.join(a.extracted_str_dir, "common"))
        self.answer[0] = True
        self.messages.clear()
        self.errors.clear()
        self.pump(300)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def select(self, *refs):
        self.app.tree.focus_force()
        self.app.tree.selection_set([f"common.str||{r}" for r in refs])
        self.pump()

    def pt(self, ref):
        return self.app.current_str_files["common.str"]["entries"][ref]["pt"]

    def type_end(self, text):
        self.app.txt_pt.insert("end", text)
        self.app.on_pt_key_release()

    def run_csv_batch(self, answer_text):
        a = self.app
        with mock.patch.object(a, "translate_batch_chunk_preserving_tokens",
                               side_effect=lambda en, **k: [answer_text] * len(en), create=True):
            a.translate_csv_rows_batch()
            state = str(a.btn_csv_stop.cget("state"))
            while a.is_batch_translating:
                self.pump(100)
        self.pump()
        return state

    def test_busca_nao_joga_o_foco_no_editor(self):
        self.select("MENU_A")
        self.assertIs(self.root.focus_lastfor(), self.app.txt_pt)  # clicar na linha leva ao editor
        other = self.app.ent_deepl_key
        other.focus_force()
        self.app.search_var.set("menu")
        self.pump(400)
        self.assertIs(self.root.focus_lastfor(), other)

    def test_desfazer_nao_traz_texto_de_outra_linha(self):
        self.select("MENU_A")
        self.select("MENU_B")
        try:
            self.app.txt_pt.edit_undo()
        except Exception:
            pass  # nada a desfazer
        self.app.on_pt_key_release()
        self.assertEqual(self.pt("MENU_B"), PT["MENU_B"])

    def test_digitar_com_varias_linhas_selecionadas(self):
        self.select("MENU_A", "MENU_B")
        self.type_end(" XYZ")
        self.assertEqual(self.app.global_translations["MENU_A"], "Menu alfa XYZ")

    def test_lote_nao_vira_manual(self):
        self.select("MENU_C")
        self.app._batch_origin = "deepl"
        self.app._update_batch_row("common.str||MENU_C", "common.str", "MENU_C", "Charlie menu", "Do lote", 1, 1)
        self.app._commit_current_row()
        self.assertEqual(self.app._origin_of("MENU_C"), "deepl")

    def test_marca_de_alteracao(self):
        self.app._save_config_and_memory()
        self.select("MENU_A")
        self.app.on_pt_key_release()
        self.assertFalse(self.app.unsaved_changes)
        self.app.txt_pt.insert("end", "!")
        self.app._commit_current_row()
        self.assertTrue(self.app.unsaved_changes)

    def test_primeira_maiuscula_mantem_nomes_com_numero(self):
        self.assertEqual(self.app._to_title_smart("PEGUE A M4A1"), "Pegue a M4A1")

    def test_lote_de_video_confirma_e_pode_parar(self):
        self.app._store_csv_item_pt(self.app.csv_rows_data[1], "")
        self.app.csv_tree.selection_set(())
        self.answer[0] = False
        self.app.translate_csv_rows_batch()
        self.assertFalse(self.app.is_batch_translating)
        self.assertIn("askyesno", self.messages)
        self.answer[0] = True
        self.assertEqual(self.run_csv_batch("Nova"), "normal")
        self.assertEqual(str(self.app.btn_csv_stop.cget("state")), "disabled")
        self.assertEqual(self.pt("VIDSUBTITLES_2"), "Nova")  # a Aba 1 acompanha

    def test_traducao_vazia_nao_apaga_legenda(self):
        self.app.csv_tree.selection_set("0")
        self.run_csv_batch("")
        self.assertEqual(self.app.csv_rows_data[0]["pt"], PT["VIDSUBTITLES_1"])

    def test_legendas_com_a_mesma_chave(self):
        self.app.csv_tree.selection_set("0")
        self.pump()
        self.app.txt_csv_pt.insert("end", " Fim")
        self.app._commit_current_csv_row()
        self.assertEqual(self.app.csv_rows_data[2]["pt"], "Primeira fala. Fim")
        self.assertEqual(self.pt("VIDSUBTITLES_1"), "Primeira fala. Fim")

    def test_desfazer_legenda_atualiza_a_aba_1(self):
        self.app._push_bulk_undo("t", {1: PT["VIDSUBTITLES_2"]}, is_csv=True)
        self.app._store_csv_item_pt(self.app.csv_rows_data[1], "NOVO")
        self.app.undo_last_bulk_action()
        self.assertEqual(self.pt("VIDSUBTITLES_2"), PT["VIDSUBTITLES_2"])

    def test_filtro_da_aba_2_mantem_a_selecao(self):
        self.app.csv_tree.selection_set("1")
        self.pump()
        self.app.refresh_csv_tree()
        self.assertEqual(self.app.csv_tree.selection(), ("1",))

    def test_aspas_na_legenda_nao_sao_erro(self):
        self.assertEqual(self.app._csv_tag_issues('Say "hi"', 'Diga "oi"'), [])

    def test_campos_do_instalador_salvos_ao_fechar(self):
        self.app._save_config_and_memory()
        self.app.inst_author_var.set("Autor de Teste")
        with mock.patch.object(self.root, "destroy"):
            self.app._on_closing()
        with open(self.app.config_file, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["inst_author"], "Autor de Teste")

    def test_erro_de_botao_vai_para_o_log(self):
        with mock.patch.object(self.mod, "log_unhandled_exception") as log:
            type(self.app)._log_ui_exception(ValueError, ValueError("x"), None)
        log.assert_called_once()


if __name__ == "__main__":
    unittest.main()
