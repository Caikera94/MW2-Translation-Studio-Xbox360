# -*- coding: utf-8 -*-
"""Tradução automática (DeepL e Google). Não usa a internet: as respostas são as que os motores deram de verdade."""
import io
import json
import logging
import os
import re
import sys
import tempfile
import threading
import unittest
import urllib.error

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

import mw2_correcoes as M  # noqa: E402
import studio_translate as T  # noqa: E402
from mw2_dicionario import PROTECTED_GLOSSARY  # noqa: E402


class V:
    def __init__(self, v):
        self.v = v

    def get(self):
        return self.v


class Fake(T.TranslationEngineMixin):
    """answers: {trecho do texto enviado: resposta}; sem resposta, devolve o próprio texto."""
    sorted_glossary = sorted(PROTECTED_GLOSSARY, key=len, reverse=True)

    def __init__(self, deepl=True, answer=None):
        self.deepl, self.answer, self.sent = deepl, answer or (lambda t: t), []

    def _is_deepl_selected(self):
        return self.deepl

    def _translate_via_deepl_api(self, texts_list, context=None):
        self.sent += texts_list
        return [self.answer(t) for t in texts_list]

    def _google_translate_resilient(self, text):
        self.sent.append(text)
        return self.answer(text)

    def one(self, en, ref=None, kind=None):
        return self.translate_batch_chunk_preserving_tokens([en], ref_ids=[ref] if ref else None, kind=kind)[0]


class Prontos(unittest.TestCase):
    def test_textos_prontos_nao_gastam_a_ia(self):
        casos = {
            ("CREDIT_X", "CLIFF HOOPER"): "CLIFF HOOPER", ("CREDIT_X", "ENGINEERING LEADS"): "LÍDERES DE ENGENHARIA",
            ("RANK_X", "Private First Class"): "Soldado de Primeira Classe", ("RANK_X", "Corporal II"): "Cabo II",
            ("WEAPON_X", "ACR Red Dot Sight"): "ACR: Mira de ponto vermelho", ("WEAPON_X", "FAL w/ Shotgun"): "FAL com escopeta",
            ("WEAPON_X", "AUG HBAR"): "AUG HBAR", ("KEY_X", "Wheel Up"): "Roda p/ cima",
            ("EXE_MONTH_FEB", "Feb"): "Fev", ("MENU_X", "Difficulty: Hardened"): "Dificuldade: Casca-Grossa",
            ("PLATFORM_X", " Leave game"): " Sair do jogo",
        }
        for deepl in (True, False):
            for (ref, en), pt in casos.items():
                with self.subTest(deepl=deepl, en=en):
                    f = Fake(deepl)
                    self.assertEqual(f.one(en, ref), pt)
                    self.assertEqual(f.sent, [])

    def test_falante_e_indicativo(self):
        out = Fake().one("^2Captain Price: ^7Hunter Two-One, wait here.", "SUBTITLE_X")
        self.assertTrue(out.startswith("^2Capitão Price: ^7Hunter 2-1, "), out)
        self.assertEqual(M.callsign_pt("Hunter Two-One Actual"), "Comandante Hunter 2-1")
        self.assertEqual(M.callsign_pt("Six-Two-Seven"), "627")
        self.assertEqual(M.callsign_pt("five-india"), "5-Índia")


class DeepL(unittest.TestCase):
    def test_frase_cortada_no_nome(self):
        """O DeepL devolvia só "Rojas" para "Rojas's right-hand man got away!"."""
        def answer(t):
            if t.startswith("- "):
                return re.sub(r"^- (<x[^>]*>Rojas</x>).*", r"- O braço direito de \1 escapou!", t)
            return re.match(r"<x[^>]*>Rojas</x>", t).group(0)
        self.assertEqual(Fake(True, answer).one("Rojas's right-hand man got away!", "FAVELA_X"),
                         "O braço direito de Rojas escapou!")

    def test_erros_vistos_nas_respostas(self):
        x = '<x id="0">'
        casos = [
            ("Trying to join game &&1/&&2", lambda t: "Tentando entrar na partida " + "".join(re.findall(r"<x.*?</x>", t)),
             "Tentando entrar na partida &&1/&&2"),
            ("Sand Bravo, running diagnostics.", lambda t: f"{x}Sand Bravo</x>A, executando diagnósticos.",
             "Sand Bravo, executando diagnósticos."),
            ("Kilo Six-One, the point is lost!", lambda t: f"{x}Kilo 6-1</x>, kilo Six-One, o ponto foi perdido!",
             "Kilo 6-1, o ponto foi perdido!"),
            ("Price, you will find out.", lambda t: "Makarov: Price, você vai descobrir.", "Price, você vai descobrir."),
        ]
        for en, answer, pt in casos:
            with self.subTest(en=en):
                self.assertEqual(Fake(True, answer).one(en, "SUBTITLE_X"), pt)

    def test_repetidas_vao_uma_vez_so(self):
        f = Fake(True, lambda t: "Porta" if "door" in t else "Feche")
        out = f.translate_batch_chunk_preserving_tokens(["Open the big door", "Close it", "Open the big door"])
        self.assertEqual((len(out), out[0], len(f.sent)), (3, out[2], 2))

    def test_texto_vai_como_xml_valido(self):
        f = Fake(True, lambda t: "sem códigos")
        f.one("Press &&1 to breach & clear, or &&2 to wait <here>", "SCRIPT_X")
        for t in f.sent:
            self.assertNotRegex(t, r"&(?!amp;|lt;|gt;)|<(?!/?x)")


class Google(unittest.TestCase):
    def test_giria_vira_ingles_simples(self):
        for en, plain in (("Take 'em out!", "Eliminate them!"), ("We're on our six", "We're on the rear"),
                          ("Roach, take point.", "Roach, lead the way."), ("Hurry up Private!", "Hurry up soldier!")):
            self.assertEqual(M.plain_english(en), plain)

    def test_devolvida_em_ingles_e_refeita(self):
        f = Fake(False, lambda t: "Salvando no disco" if t == t.lower() else t)
        self.assertEqual(f.one("SAVING TO DISK", "PLATFORM_X"), "SALVANDO NO DISCO")

    def test_conhecidas_saem_prontas_e_o_resto_vai_sozinho(self):
        f = Fake(False, lambda t: "Há muitos deles!")
        self.assertEqual(f.one("There's too many of them! Back up!", "SUBTITLE_X"), "Há muitos deles! Para trás!")
        self.assertEqual(f.sent, ["There's too many of them!"])


class Regras(unittest.TestCase):
    def test_acertos_pelo_ingles(self):
        for en, pt, certo, kind in (
                ("Create a class", "Crie uma aula", "Crie uma classe", "ui"),
                ("Leave the party?", "Sair da festa?", "Sair do grupo?", "ui"),
                ("Press and hold ^3&&1^7 to board.", "Mantenha pressionados ^3&&1^7 para embarcar.",
                 "Segure ^3&&1^7 para embarcar.", "game"),
                ("Unlock killstreak.", "Desbloquear o killstreak.", "Desbloquear a série de baixas.", "ui"),
                ('"Revenge." - Francis Bacon', '"Vingança." -Francisco Bacon', '"Vingança." - Francis Bacon', "game"),
                ("The class is over.", "A classe acabou.", "A classe acabou.", "dialogue"),
                ("Of course.", "O curso.", "O curso.", "dialogue")):
            with self.subTest(en=en):
                out = M.fix_by_source(en, pt, kind)
                self.assertEqual(out, certo)
                self.assertEqual(M.fix_by_source(en, out, kind), out)


class Resp(io.BytesIO):
    status = 200


class Servidor:
    """DeepL simulado: uma vaga de glossário, como no plano Free."""

    def __init__(self, falhas=()):
        self.gloss, self.n, self.falhas, self.pedidos = None, 0, list(falhas), []

    def open(self, req, timeout=None):
        def err(code, msg, hdr=None):
            return urllib.error.HTTPError(req.full_url, code, msg, hdr or {}, io.BytesIO(json.dumps({"message": msg}).encode()))
        body = json.loads(req.data) if req.data else {}
        if "/glossaries" in req.full_url:
            if req.get_method() == "GET":
                return Resp(json.dumps({"glossaries": [self.gloss] if self.gloss else []}).encode())
            if req.get_method() == "DELETE":
                self.gloss = None
                return Resp(b"")
            if self.gloss:
                raise err(456, "Too many glossaries")
            self.n += 1
            self.gloss = {"glossary_id": f"g{self.n}", "name": body["name"]}
            return Resp(json.dumps(self.gloss).encode())
        self.pedidos.append(body)
        if self.falhas:
            f = self.falhas.pop(0)
            raise f if not isinstance(f, tuple) else err(*f)
        gid = body.get("glossary_id")
        if gid and gid != (self.gloss or {}).get("glossary_id"):
            raise err(404, "Glossary not found")
        return Resp(json.dumps({"translations": [{"text": "ok"} for _ in body["text"]]}).encode())


class Rede(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        logging.disable(logging.CRITICAL)  # os erros são simulados: não vão para o log do Studio
        self.addCleanup(logging.disable, logging.NOTSET)
        self.sleep, T.time.sleep = T.time.sleep, lambda s: None
        self.addCleanup(lambda: setattr(T.time, "sleep", self.sleep))

    def motor(self, srv):
        class Motor(T.TranslationEngineMixin):
            def _get_deepl_opener(self):
                return srv

            def _mark_dirty(self, *a):
                pass

            def _save_config(self, *a, **k):
                pass
        m = Motor()
        m.deepl_key_var, m.use_deepl_glossary_var = V("chave-de-teste:fx"), V(True)
        m.deepl_glossary_cache, m._deepl_glossary_lock, m._deepl_glossary_warned = {}, threading.Lock(), True
        m.deepl_glossary_file = os.path.join(self.dir.name, "g.tsv")
        m.root = type("R", (), {"after": lambda *a: None})()
        return m

    def test_glossario_tomado_por_outro_studio_e_recriado(self):
        srv = Servidor()
        m = self.motor(srv)
        self.assertEqual(m._translate_via_deepl_api(["Hi there"], context="c"), ["ok"])
        srv.gloss = {"glossary_id": "outro", "name": "MW3 Translation Studio PT-BR"}
        self.assertEqual(m._translate_via_deepl_api(["Hi there"], context="c"), ["ok"])
        self.assertEqual(srv.pedidos[-1]["glossary_id"], srv.gloss["glossary_id"])
        self.assertIn("MW2", srv.gloss["name"])

    def test_glossario_pessoal_nunca_e_apagado(self):
        srv = Servidor()
        srv.gloss = {"glossary_id": "meu", "name": "Glossário pessoal"}
        self.assertEqual(self.motor(srv)._translate_via_deepl_api(["Hi"], context="c"), ["ok"])
        self.assertEqual(srv.gloss["glossary_id"], "meu")

    def test_servidor_ocupado_queda_e_instrucao_recusada(self):
        for falhas in ([(429, "busy", {"Retry-After": "1"})] * 4, [ConnectionResetError("x")] * 2,
                       [(400, "custom_instructions not supported")]):
            with self.subTest(falhas=falhas[0]):
                m = self.motor(Servidor(falhas))
                m.use_deepl_glossary_var = V(False)
                self.assertEqual(m._translate_via_deepl_api(["Hi"], context="c"), ["ok"])

    def test_termos_do_usuario_valem_e_os_novos_entram(self):
        m = self.motor(Servidor())
        with open(m.deepl_glossary_file, "w", encoding="utf-8") as f:
            f.write("# meu\nUAV\tDrone espião\nweapons free\tarmas liberadas\n")
        d = dict(m._load_deepl_glossary_entries())
        self.assertEqual((d["UAV"], d["weapons free"], d["riot shield"]), ("Drone espião", "fogo livre", "escudo antimotim"))

    def test_glossario_padrao_valido(self):
        ens = [e.lower() for e, _ in T.DEEPL_GLOSSARY_DEFAULT]
        self.assertEqual(len(ens), len(set(ens)))
        for i in T.MT_DIALOGUE_INSTRUCTIONS + T.MT_UI_INSTRUCTIONS:
            self.assertLessEqual(len(i), 300)
        self.assertLessEqual(max(len(T.MT_DIALOGUE_INSTRUCTIONS), len(T.MT_UI_INSTRUCTIONS)), 10)


if __name__ == "__main__":
    unittest.main()
