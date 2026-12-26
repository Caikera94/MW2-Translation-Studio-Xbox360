# -*- coding: utf-8 -*-
"""Motores de tradução (DeepL / Google) com proteção de tokens do CoD."""
import collections
import http.client

from studio_common import *  # noqa: F401,F403
from mw2_correcoes import (
    BRAND_NAMES, CALLSIGN_RE, FIXED_NAMES, GOOGLE_LINES, RADIO_LINES, RANK_ABBREV_RE, RANK_ABBREVIATIONS,
    SPEAKER_NAMES, callsign_pt, came_back_in_english, fix_article, fix_by_source, fix_portuguese, plain_english, ready_translation,
    translate_speaker, untranslated_ui,
)

DEEPL_GLOSSARY_NAME = "MW2 Translation Studio PT-BR"
# Glossários criados pelos Studios (este, o MW1 e o MW3). No plano Free a conta só tem 1 glossário: quando o
# outro Studio ocupou a vaga, o glossário dele pode ser trocado, porque cada Studio recria o seu quando precisa.
# Glossários com qualquer outro nome são do usuário e nunca são apagados.
STUDIO_GLOSSARY_NAMES = (DEEPL_GLOSSARY_NAME, "MW1 Translation Studio PT-BR", "MW3 Translation Studio PT-BR")

# Contexto enviado ao DeepL junto com cada lote (parâmetro 'context': não é traduzido nem cobrado).
# Falas (legendas da campanha e dos vídeos)
MT_GAME_CONTEXT = (
    "Subtitles and on-screen text from the military first-person shooter video game "
    "Call of Duty: Modern Warfare 2 (2009). Most lines are radio chatter, orders and banter between "
    "Task Force 141 and US Army Rangers during combat against Makarov's Ultranationalists and the Russian invasion "
    "of the United States. The Brazilian Portuguese "
    "subtitles are concise and natural, address people as 'você' with standard imperatives "
    "(Vá, Abra, Lance, Fique, Não confie; never the 'tu' forms abre, lança, fica), and keep call signs and "
    "character names (Price, Soap, Roach, Ghost, Shepherd, Makarov, Foley, Dunn, Ramirez, Nikolai, Rojas) "
    "untranslated; "
    "military ranks are translated (Captain -> Capitão). The player and the soldiers are men: use masculine "
    "forms when addressing them (Fique quieto, Pronto?)."
)
# Interface (menus, opções, armas, mensagens do sistema)
MT_UI_CONTEXT = (
    "User interface text of the Xbox 360 version of the video game Call of Duty: Modern Warfare 2 (2009): "
    "menus, options, weapons, attachments, credits, Special Ops and system/save data messages of the single-player "
    "campaign. Keep Xbox terms (Xbox LIVE, Xbox Guide, gamertag, System Link); 'achievement' is 'conquista'. Translate "
    "into standard Brazilian Portuguese game UI terminology: concise labels, infinitive verbs for actions "
    "(Salvar, Pular missão), 'você' for the player (masculine). Translate mode, award and difficulty names; keep "
    "only weapon models, vehicles and brand names (ACR, SCAR-H, M4A1, AK-47, Barrett .50cal, Intervention, "
    "Stryker, Black Hawk). "
    "A killstreak is 'série de baixas'; to kick a player is 'expulsar'; a clip in the video menus is a 'clipe' (video), "
    "not a magazine; 'Hold' an area in mission descriptions means to keep control of it."
)
# Instruções do DeepL ('custom_instructions': até 10, de até 300 caracteres; não são cobradas). Medição real de
# 23/12/2026: "oscar mike" ficava em inglês, "Overlord out" virava "fim de transmissão"
MT_DIALOGUE_INSTRUCTIONS = (
    "Use natural, concise Brazilian Portuguese, like dubbed war movies and official Call of Duty subtitles.",
    "Address people with 'você'/'vocês' and imperative verbs (Vá, Abra, Fique, Mexam-se). Never use 'tu' forms or "
    "European Portuguese.",
    "Translate military radio slang by meaning: 'contact' = contato, 'clear' = limpo, 'bird' or 'helo' = helicóptero, "
    "'tango' = alvo, 'on our six' = na nossa retaguarda, 'oscar mike' = a caminho, 'out' = desligo, 'over' = câmbio.",
    "'Take point' = vá na frente, 'stay frosty' = fique atento, 'foot-mobiles' = inimigos a pé, 'dustoff' = evacuação, "
    "'be advised' = atenção, 'sidearm' = arma secundária, 'secondaries' = explosões secundárias.",
    "Always keep the name of the person or call sign being addressed (Roach, Ramirez, Overlord, Hunter 2-1).",
    "Keep the length close to the original; never add explanations or words that are not in the source.",
)
MT_UI_INSTRUCTIONS = (
    "Use standard Brazilian Portuguese video game interface terms, short and natural.",
    "Never use European Portuguese (use 'equipe', 'tela', 'arquivo', 'controle', 'usuário').",
    "A 'match' is 'partida', a 'lobby' is 'sala', a 'party' is 'grupo', a 'killstreak' is 'série de baixas', a "
    "'headshot' is 'tiro na cabeça', the 'Hardened' difficulty is 'Casca-Grossa', the 'host' is 'host'.",
    "Buttons and menu commands use the infinitive (Sair, Atualizar, Excluir). Translate every line, never leave "
    "ordinary English words untranslated.",
    "Keep the length close to the original; never add explanations or words that are not in the source.",
)
# Prefixos de chave que são interface (o resto: falas ou objetivos/dicas da campanha)
_UI_KEY_PREFIXES = (
    "MENU_", "EXE_", "PLATFORM_", "PMC_", "WEAPON_", "RANK_", "KEY_", "GAME_", "CGAME_", "PATCH_", "PAINTER_",
    "MESSAGEBOX_", "COOP_", "NETWORK_", "XBOXLIVE_", "PRESENCE_", "CHALLENGE_", "PERKS_", "KILLSTREAKS_",
    "MPUI_", "MP_", "DLC_",
    # MW2: classes e descrições dos modos do multiplayer, veículos e nomes dos pontos de salvamento
    "CLASS_", "OBJECTIVES_", "VEHICLENAME_", "AUTOSAVE_",
)
_DIALOGUE_KEY_PREFIXES = ("SUBTITLE_", "VIDSUBTITLES_")

# Contagens (&&1 / %d antes de um substantivo no plural: "Kill &&1 enemies", "find &&1 more players"):
# a IA recebe um número no lugar do marcador, para montar a frase como faria com um número de verdade.
# Com o marcador à vista o DeepL inventava "&&1 s de queda" e o Google jogava o &&1 para o fim da frase.
_COUNT_SLOT_RE = re.compile(r"&&\d+|%[di]")
_COUNT_STANDINS = ("37", "53", "67", "73", "83", "97", "43", "59")
_NOT_PLURAL_WORDS = {
    "is", "was", "has", "its", "this", "his", "hers", "us", "as", "yes", "plus", "less", "bonus", "focus",
    "across", "status", "pass", "gas", "boss", "loss", "miss", "kiss", "class", "glass", "press", "always",
    "towards", "afterwards", "perhaps", "does", "goes", "thus", "unless", "versus", "vs", "series",
}

_SPEAKER_RE = re.compile(r"\^\d([^:\^\n]{1,35}):\s*\^\d")

# Nome de tecla entre códigos de cor ("Bottom ^2END^7", "^3F1^7 Toggle Controls"): vai inteiro como código,
# senão a IA traduzia a tecla ("^2Fim^7", "^2FINAL^7")
_KEY_NAME_TOKEN = r"\^\d(?:F\d{1,2}|ESC|END|HOME|PGUP|PGDN|SPACE|ENTER|TAB|DEL|INS|UP|DN|LA|RA|[A-Z])\^7"
# Tudo que é protegido antes de ir para a IA: códigos do jogo (dicionário) + a quebra de linha literal '\n'
# Ícones de botão do Xbox 360 (caracteres de controle 0x01-0x1F: A B X Y LB RB...). O XML do DeepL não aceita esses
# caracteres ("Tag handling parsing failed ... invalid token") e 0x01-0x03 já são os marcadores internos daqui.
# Durante a tradução cada ícone vira um caractere de uso privado (U+E001-U+E01F) e volta no fim.
_ICON_SHIFT = 0xE000
_ICON_RE = re.compile("[\ue001-\ue01f]")
# Ícone que abre o texto ("✕ Join Game"): fica fora do envio e volta no mesmo lugar. Não vale quando ele faz parte
# da frase ("✕ or ◯ to continue"): aí vai protegido como código.
# O mesmo para o botão que abre a linha ("[{+attack}] Boost"): o Google devolvia "Aumento [{+attack}]"
_LEAD_BUTTON_RE = re.compile(r"((?:\^\d)*\[\{[^}]+\}\](?:\^\d)*\s+)(?=[A-Z])")
_LEAD_ICON_RE = re.compile(r"((?:[\ue001-\ue01f]\s*)+)(?!(?:or|and|to|for|if|when|while|then|is)\b)(?=[A-Za-z])")


def _icons_to_private(text):
    return CR_BUTTON_GLYPH_RE.sub(lambda m: chr(_ICON_SHIFT + ord(m.group(0))), text or "")


def _icons_from_private(text):
    return _ICON_RE.sub(lambda m: chr(ord(m.group(0)) - _ICON_SHIFT), text or "")


_MASK_TOKEN_RE = re.compile(
    _KEY_NAME_TOKEN + r"|(?:\^\d\s*)+[\ue001-\ue01f](?:\s*\^\d)+|[\ue001-\ue01f]|(?:"
    + COMBO_TOKEN_RE.pattern + r")|\\n")
# Caracteres invisíveis que o Google às vezes devolve ("arrasados​​ lá"): a fonte do jogo não tem
_INVISIBLE_CHARS_RE = re.compile("[​‌‍⁠﻿­]")

# Pares de aspas no ORIGINAL (inglês): "duplas" ou 'simples' (apóstrofos como em "don't" não contam)
# Dentro das aspas simples pode haver apóstrofo entre letras ('Don't move,' / 'the Russian's toy')
_SRC_QUOTE_SPAN_RE = re.compile(
    r'"([^"\n]{1,200})"'
    r"|(?<![A-Za-z0-9])'((?:[^'\n]|(?<=[A-Za-z])'(?=[A-Za-z])){1,80}?)'(?![A-Za-z0-9])"
)
# Pares de aspas na TRADUÇÃO: retas, curvas (“ ” ‘ ’) ou angulares (« »); a aspa de fechamento pode vir
# colada na palavra seguinte (o Google às vezes devolve "'Soap'MacTavish")
# Dentro das aspas simples pode haver o possessivo "'s" ('crow's nest'): ele não fecha as aspas (antes saía
# "'crow' s nest'")
_OUT_QUOTE_SPAN_RE = re.compile(
    r'[“"«]\s*([^“”"«»\n]{1,200}?)\s*[”"»]'
    r"|(?<![\wÀ-ÿ])[‘']\s*((?:[^‘’'\n]|['’](?=s\b)){1,80}?)\s*[’'](?!s\b)"
)

# O mw2_dicionario.py veio do projeto do MW3 (Sandman, Frost, Grinch...); estes são personagens, indicativos e
# termos do MW2 (2009) que também não devem ser traduzidos. Complete se achar outro nome sendo traduzido pela IA.
GAME_EXTRA_PROTECTED_NAMES = [
    "Roach", "Ghost", "Dunn", "Rojas", "Alejandro Rojas", "Meat", "Royce", "Toad", "Archer", "Scarecrow", "Ozone",
    "Worm", "Rook", "Hornet", "Honey Badger", "Overlord", "Raptor", "Allen",
    "Viktor", "Vladimir Makarov", "Anatoly", "Kiril", "Zakhaev", "Imran Zakhaev", "Kamarov", "Gaz",
    "Warpig", "Outlaw", "Big Bird", "Baseplate", "Wolfhound", "OpFor",
    # "Task Force 141", "Shadow Company" e "Gold Eagle" têm tradução fixa (mw2_correcoes.FIXED_NAMES)
    # "Ultranationalist(s)" e "Loyalist(s)" NÃO entram: viram "ultranacionalista(s)" e "legalista(s)".
    # Patentes ("Captain", "General", "Sergeant") NÃO entram aqui: precisam virar "Capitão", "General"...
]

# Nomes que também são palavras comuns em inglês: o Google tende a traduzir ("Price" -> "Preço",
# "Soap" -> "Sabão", "Ghost" -> "Fantasma"), então no Google eles continuam escondidos como CODTKnX.
# Os termos precisam ser iguais (em minúsculas) aos do PROTECTED_GLOSSARY / GAME_EXTRA_PROTECTED_NAMES.
GOOGLE_ONLY_PROTECTED = set()
AMBIGUOUS_NAME_WORDS = {
    "price", "soap", "ghost", "roach", "truck", "frost", "burns", "shepherd", "overlord", "baseplate",
    "kingfish", "grizzly", "valkyrie", "warhammer", "sandman", "griffin", "predator", "reaper", "hellfire",
    "stinger", "javelin", "juggernaut", "claymore", "bouncing betty", "little bird", "littlebird",
    "black hawk", "pave low", "osprey", "hind", "volk", "archer", "toad", "scarecrow", "ozone", "meat",
    "worm", "rook", "hornet", "warpig", "ramirez", "nikolai", "rojas", "allen", "dunn", "semtex", "emp", "gold eagle", "big bird", "wolfhound", "outlaw",
}

# Glossário padrão do DeepL, alinhado com a terminologia da tradução oficial do MW2 Campaign Remastered.
# Nomes próprios (Price, Soap, Gaz...) já são protegidos pelo PROTECTED_GLOSSARY do mw2_dicionario.py.
# O arquivo glossario_deepl.tsv do usuário nunca é trocado: as linhas dele valem sobre estas, e os termos novos daqui
# entram junto com elas. Termos conferidos na tradução do MW2 já usada no projeto (23/12/2026).
DEEPL_GLOSSARY_DEFAULT = [
    # Rádio e combate
    ("Ultranationalists", "ultranacionalistas"),
    ("Ultranationalist", "ultranacionalista"),
    ("Loyalists", "legalistas"),
    ("Loyalist", "legalista"),
    ("weapons free", "fogo livre"),
    ("danger close", "perigo próximo"),
    ("LZ", "zona de pouso"),
    ("landing zone", "zona de pouso"),
    ("Roger that", "Entendido"),
    ("Solid copy", "Entendido"),
    ("Copy all", "Tudo copiado"),
    ("Tally target", "alvo avistado"),
    ("tango down", "alvo abatido"),
    ("tangos", "alvos"),
    ("fireteam", "equipe de ataque"),
    ("fire team", "equipe de ataque"),
    ("fire teams", "equipes de ataque"),
    ("hostiles", "hostis"),
    ("friendlies", "aliados"),
    ("friendly fire", "fogo amigo"),
    ("foot-mobiles", "inimigos a pé"),
    ("bogeys", "inimigos"),
    ("oscar mike", "a caminho"),
    ("evac", "evacuação"),
    ("evac site", "local de evacuação"),
    ("exfil", "extração"),
    ("exfil point", "ponto de extração"),
    ("extraction point", "ponto de extração"),
    ("rally point", "ponto de encontro"),
    ("safehouse", "abrigo"),
    ("safe house", "refúgio"),
    ("covering fire", "fogo de cobertura"),
    ("suppressing fire", "fogo de supressão"),
    ("suppressive fire", "fogo de supressão"),
    ("last mag", "último carregador"),
    ("sidearm", "arma secundária"),
    ("crow's nest", "ninho do corvo"),
    ("dustoff", "evacuação"),
    ("fast movers", "caças"),
    ("bingo fuel", "limite de combustível"),
    # Armas e equipamentos
    ("thermite", "termita"),
    ("UAV", "VANT"),
    ("UAVs", "VANTs"),
    ("Counter-UAV", "Anti-VANT"),
    ("heartbeat sensor", "sensor de pulsação"),
    ("riot shield", "escudo antimotim"),
    ("frag grenade", "granada de fragmentação"),
    ("frag grenades", "granadas de fragmentação"),
    ("smoke grenade", "granada de fumaça"),
    ("flashbang", "granada de luz"),
    ("flashbangs", "granadas de luz"),
    ("flash grenade", "granada de luz"),
    ("stun grenade", "granada de atordoamento"),
    ("throwing knife", "faca de arremesso"),
    ("tactical knife", "faca tática"),
    ("sentry gun", "sentinela"),
    ("sentry guns", "sentinelas"),
    ("red dot sight", "mira de ponto vermelho"),
    ("red dot", "mira de ponto vermelho"),
    ("holographic sight", "mira holográfica"),
    ("thermal scope", "mira térmica"),
    ("thermal sight", "mira térmica"),
    ("ACOG sight", "mira ACOG"),
    ("foregrip", "empunhadura frontal"),
    ("night vision goggles", "óculos de visão noturna"),
    ("night vision", "visão noturna"),
    ("grenade launcher", "lança-granadas"),
    ("sniper rifle", "fuzil de precisão"),
    ("sniper rifles", "fuzis de precisão"),
    ("assault rifle", "fuzil de assalto"),
    ("shotgun", "escopeta"),
    ("supply drop", "entrega de suprimentos"),
    ("care package", "pacote de ajuda"),
    ("airstrike", "ataque aéreo"),
    ("tactical insertion", "inserção tática"),
    ("snowmobile", "moto de neve"),
    ("oil rig", "plataforma de petróleo"),
    # Interface e modos
    ("Press and hold", "segure"),
    ("perk", "vantagem"),
    ("perks", "vantagens"),
    ("killstreak", "série de baixas"),
    ("killstreaks", "séries de baixas"),
    ("kill streak", "série de baixas"),
    ("deathstreak", "série de mortes"),
    ("deathstreaks", "séries de mortes"),
    ("Hardened", "Casca-Grossa"),
    ("Veteran", "Veterano"),
    ("Special Ops", "Operações Especiais"),
    ("Time Trial", "Contra o Relógio"),
    ("Search and Destroy", "Localizar e Destruir"),
    ("Team Deathmatch", "Mata-Mata em Equipe"),
    ("Capture the Flag", "Capture a Bandeira"),
    ("playlist", "lista de jogos"),
    ("playlists", "listas de jogos"),
    ("game lobby", "sala de jogo"),
    ("match bonus", "bônus da partida"),
    ("friend list", "lista de amigos"),
    ("Aim Assist", "assistência de mira"),
    ("intel item", "item de inteligência"),
    ("intel items", "itens de inteligência"),
]
# Termos do arquivo criado por versões antigas do Studio, com a tradução que não vale mais
OLD_GLOSSARY_DEFAULTS = {"weapons free": "armas liberadas", "Bravo Six": "Bravo Seis", "UAV": "VANT",
                         "fireteam": "equipe de combate"}
DEFAULT_DEEPL_GLOSSARY_TSV = (
    "# Glossário do DeepL para o MW2 Translation Studio (MW2)\n"
    "# Formato: termo em inglês<TAB>tradução em português (uma linha por termo).\n"
    "# Use só termos inequívocos: palavras genéricas (ex.: \"clear\", \"contact\") podem forçar traduções erradas.\n"
    "# Uma linha sua vale sobre o glossário padrão do Studio; para desligar um termo padrão, repita o inglês nos dois\n"
    "# lados. Ao salvar este arquivo, o Studio recria o glossário no DeepL na próxima tradução.\n"
    + "".join(f"{en}\t{pt}\n" for en, pt in DEEPL_GLOSSARY_DEFAULT)
)


class TranslationEngineMixin:
    # =========================================================================
    # CONTROLES DA CHAVE DEEPL E PASTAS
    # =========================================================================
    def toggle_deepl_key_visibility(self):
        self.show_key = not self.show_key
        if self.show_key:
            self.ent_deepl_key.config(show="")
            self.btn_toggle_key.config(text="🙈 Ocultar")
        else:
            self.ent_deepl_key.config(show="*")
            self.btn_toggle_key.config(text="👁 Mostrar")

    def save_api_key_feedback(self):
        self._save_config_and_memory()
        self.lbl_api_status.config(text="✅ Configuração salva!", foreground="#006600")
        self.root.after(4000, lambda: self.lbl_api_status.config(text=""))

    def _get_deepl_base_url(self, key):
        clean_key = key.strip()
        if clean_key.lower().endswith(":fx"):
            return "https://api-free.deepl.com"
        return "https://api.deepl.com"

    def _get_deepl_opener(self):
        if not hasattr(self, "_deepl_opener") or self._deepl_opener is None:
            self._deepl_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return self._deepl_opener

    def check_deepl_usage(self):
        key = self.deepl_key_var.get().strip()
        if not key:
            messagebox.showwarning("Chave Ausente", "Insira a sua DeepL API Key no campo ao lado primeiro!")
            return

        base_url = self._get_deepl_base_url(key)
        url = f"{base_url}/v2/usage"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"DeepL-Auth-Key {key}",
                "User-Agent": "MW2TranslationStudio/1.0"
            }
        )
        try:
            opener = self._get_deepl_opener()
            with opener.open(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            used = data.get("character_count", 0)
            limit = data.get("character_limit", 500000)
            pct = (used / limit * 100.0) if limit > 0 else 0.0
            remaining = max(0, limit - used)
            self._save_config_and_memory()
            messagebox.showinfo(
                "Status da Conta DeepL",
                f"Chave autenticada com sucesso!\n\n"
                f"• Caracteres usados: {used:,}\n"
                f"• Limite mensal: {limit:,}\n"
                f"• Restante disponível: {remaining:,} ({100 - pct:.1f}% livre)"
            )
        except urllib.error.HTTPError as he:
            if he.code == 403:
                messagebox.showerror("Erro 403", "Chave de API da DeepL inválida ou não autorizada.")
            else:
                messagebox.showerror("Erro HTTP", f"Erro ao consultar DeepL: HTTP {he.code}")
        except Exception as e:
            messagebox.showerror("Erro de Conexão", f"Não foi possível conectar ao DeepL:\n{e}")

    # =========================================================================
    # MOTORES DE TRADUÇÃO INTELIGENTE (DEEPL + DEEP-TRANSLATOR + FALLBACK)
    # =========================================================================
    def _is_deepl_selected(self):
        return "deepl" in self.api_provider_var.get().lower()

    def _extract_speaker_prefix(self, text):
        m = re.match(r'^(\^\d[^:\n]{1,35}:\s*\^\d\s*)(.*)$', text, flags=re.DOTALL)
        if m:
            return m.group(1), m.group(2)
        return "", text

    def _detect_word_by_word_color(self, text):
        words = text.split()
        if len(words) >= 4:
            first_c = re.match(r'^(\^\d)\S+', words[0])
            if first_c:
                cand_color = first_c.group(1)
                if sum(1 for w in words if w.startswith(cand_color)) >= len(words) * 0.75:
                    clean = " ".join([w[len(cand_color):] if w.startswith(cand_color) else w for w in words])
                    return cand_color, clean
        return None, text

    def _apply_word_by_word_color(self, color_tag, text):
        return " ".join([f"{color_tag}{w}" if not w.startswith("^") else w for w in text.split()])

    def _mask_segment(self, segment, use_xml_tags=False, apply_pre_subs=None, ambiguous_names_only=None,
                      fixed_texts=None, count_standins=True):
        """Protege códigos do jogo e nomes antes de enviar o texto à IA.

        DeepL (use_xml_tags=True): o termo protegido continua VISÍVEL dentro de <x id="N">Price</x>
        (tag ignorada na tradução), então o DeepL entende a frase inteira ("Use a <x>Predator</x> missile").
        Google: só nomes que também são palavras comuns em inglês (Price, Soap, Ghost...) viram CODTKnX;
        nomes inequívocos (Makarov, Nikolai) seguem como texto normal.
        PRE_TRANSLATION_SUBS (trocar frases inglesas por português ANTES da tradução) só é usado no Google:
        no DeepL ele gerava frases mistas ("Mantenha pressionado ... to pick up the turret") — lá quem
        garante a terminologia é o glossário."""
        if apply_pre_subs is None:
            apply_pre_subs = not use_xml_tags
        if ambiguous_names_only is None:
            ambiguous_names_only = not use_xml_tags

        work = segment
        if apply_pre_subs:
            work = plain_english(work)
            for pattern, repl in PRE_TRANSLATION_SUBS:
                work = pattern.sub(repl, work)

        token_map = []

        def store_token(raw_val, no_space_before=False, no_space_after=False, ws_before=None, ws_after=None,
                        src_next=""):
            idx = len(token_map)
            token_map.append({
                "raw": raw_val,
                "no_space_before": no_space_before,
                "no_space_after": no_space_after,
                # Só para códigos do jogo: espaçamento original em volta do código (restaurado depois)
                "ws_before": ws_before,
                "ws_after": ws_after,
                # Caractere que vinha logo depois do termo no inglês (para desfazer mudanças da IA)
                "src_next": src_next,
            })
            return f"\x02{idx}\x03"  # sentinela temporária (sem letras: não casa com o glossário)

        # Frases já prontas em português (\x01N\x01): vão protegidas — o Google estragava "Andem!" ("E aí!")
        if fixed_texts:
            def _fixed(m):
                s, e = m.start(), m.end()
                tok = store_token(fixed_texts[int(m.group(1))], src_next=m.string[e] if e < len(m.string) else " ")
                token_map[-1]["src_prev_ws"] = s > 0 and m.string[s - 1].isspace()
                token_map[-1]["src_next_ws"] = e < len(m.string) and m.string[e].isspace()
                return tok
            work = re.sub(r"\x01(\d+)\x01", _fixed, work)

        out_parts = []
        last_end = 0
        standins = [n for n in _COUNT_STANDINS if n not in work] if count_standins else []
        # Códigos do jogo + quebra de linha '\n' (quando uma frase continua na linha de baixo, a quebra vai
        # para a IA como código protegido NA POSIÇÃO ORIGINAL e volta no ponto correspondente da tradução)
        for m in _MASK_TOKEN_RE.finditer(work):
            start, end = m.start(), m.end()
            raw_token = m.group(0)
            out_parts.append(work[last_end:start])

            prev_char = work[start - 1] if start > 0 else " "
            next_char = work[end] if end < len(work) else " "

            if standins and self._is_count_slot(work, start, end):
                # Contagem: vai como número (some de novo no _unmask_segment)
                num = standins.pop(0)
                token_map.append({"raw": raw_token, "standin": num, "no_space_before": False,
                                  "no_space_after": False, "ws_before": None, "ws_after": None, "src_next": ""})
                out_parts.append(num)
                last_end = end
                # "37 time(s)" confundia o DeepL ("Veja o(s) momento(s)..."): vai "37 times" e o "(es)"/"(s)"
                # volta na palavra em português ("vez(es)", "jogador(es)")
                paren = re.match(r"[ \t]+[A-Za-z][A-Za-z'-]*\(s\)", work[end:])
                if paren:
                    out_parts.append(paren.group(0)[:-3] + "s")
                    last_end = end + paren.end()
                    token_map[-1]["plural_paren"] = True
                continue
            no_sp_before = prev_char in (":", "/", "-", '"')
            no_sp_after = next_char in (":", "/", "-", '"', ",", ".", "!", "?")

            # Separa o marcador das palavras vizinhas (ex.: "hold^3 &&1 ^7to" -> "hold [código] to"),
            # senão a IA recebe palavras coladas; o espaçamento original volta no _unmask_segment.
            # Espaçamento exato em volta do código ("Source:     &&1", "^3[{+stance}]^7  to"): volta igual
            placeholder = store_token(raw_token, no_sp_before, no_sp_after,
                                      ws_before=re.search(r"[ \t]*$", work[:start]).group(0),
                                      ws_after=re.match(r"[ \t]*", work[end:]).group(0))
            # Vizinhos no inglês: para desfazer letra grudada ("Expulsar &&1a?") e código que a IA mudou de lugar
            token_map[-1]["src_prev_alnum"] = start > 0 and work[start - 1].isalnum()
            token_map[-1]["src_next_alpha"] = end < len(work) and work[end].isalpha()
            if prev_char.isalnum():
                placeholder = " " + placeholder
            if next_char.isalnum():
                placeholder = placeholder + " "
            out_parts.append(placeholder)
            last_end = end

        out_parts.append(work[last_end:])
        work = "".join(out_parts)

        # Nomes com tradução fixa ("Shadow Company"), indicativos ("Hunter Two-One" -> "Hunter 2-1") e patentes
        # abreviadas ("Cpl. Dunn"): vão protegidos e voltam já em português, nos dois motores
        def _fixed_pt(pt_of):
            def _sub(m_obj):
                raw = pt_of(m_obj)
                if raw is None:
                    return m_obj.group(0)
                e_idx, full_str = m_obj.end(), m_obj.string
                next_ch = full_str[e_idx] if e_idx < len(full_str) else " "
                tok = store_token(raw, False, next_ch in (",", ".", "!", "?", ":", ";"), src_next=next_ch)
                token_map[-1]["glossary_pt"] = True
                token_map[-1]["src_prev_ws"] = m_obj.start() > 0 and full_str[m_obj.start() - 1].isspace()
                token_map[-1]["src_next_ws"] = e_idx < len(full_str) and full_str[e_idx].isspace()
                return tok
            return _sub
        for rx, pt in FIXED_NAMES:
            work = rx.sub(_fixed_pt(lambda _m, pt=pt: pt), work)
        work = CALLSIGN_RE.sub(_fixed_pt(lambda m_obj: callsign_pt(m_obj.group(0))), work)
        work = RANK_ABBREV_RE.sub(_fixed_pt(lambda m_obj: RANK_ABBREVIATIONS[m_obj.group(1)]), work)

        terms = self.protected_terms_for_mt(ambiguous_only=ambiguous_names_only)
        for term in terms:
            pattern = re.compile(r'(?<![A-Za-z0-9_])' + re.escape(term) + r'(?![A-Za-z0-9_])')

            def _replace_glossary(m_obj):
                e_idx = m_obj.end()
                full_str = m_obj.string
                next_ch = full_str[e_idx] if e_idx < len(full_str) else " "
                no_sp_after = next_ch in (",", ".", "!", "?", ":", ";")
                tok = store_token(m_obj.group(0), False, no_sp_after, src_next=next_ch)
                token_map[-1]["src_prev_ws"] = m_obj.start() > 0 and full_str[m_obj.start() - 1].isspace()
                token_map[-1]["src_next_ws"] = e_idx < len(full_str) and full_str[e_idx].isspace()
                return tok

            work = pattern.sub(_replace_glossary, work)

        if use_xml_tags:
            work = html.escape(work, quote=False)
            work = re.sub(
                r"\x02(\d+)\x03",
                lambda m: f'<x id="{m.group(1)}">{html.escape(token_map[int(m.group(1))]["raw"], quote=False)}</x>',
                work,
            )
        else:
            work = re.sub(r"\x02(\d+)\x03", lambda m: f"CODTK{m.group(1)}X", work)

        return work, token_map

    @staticmethod
    def _is_count_slot(text, start, end):
        """&&1 / %d usado como QUANTIDADE: vem depois de outra palavra (não abre a frase, como em
        "&&1 wins!") e é seguido, em até 4 palavras, por um substantivo no plural ou "more"/"times"."""
        if not _COUNT_SLOT_RE.fullmatch(text[start:end]):
            return False
        before = text[:start]
        # No começo do texto só vale se o plural vier logo ("&&1 votes", "&&1 potential games found");
        # "&&1 has been banned" / "&&1 is ready" são nomes de jogador
        at_start = not before.strip()
        if not at_start and not re.search(r"[A-Za-z]{2,}[ \t]+$", before):
            return False
        m = re.match(r"((?:[ \t]+[A-Za-z][A-Za-z'-]*(?:\(s\))?){1,4})", text[end:])
        if not m:
            return False
        words = m.group(1).split()
        if at_start:
            words = words[:2]
        for i, w in enumerate(words):
            lw = w.lower().strip("'")
            if lw.endswith("(s)"):  # "&&1 time(s)", "&&1 player(s)"
                return True
            if lw in ("more", "times", "additional", "extra", "seconds", "minutes"):
                return True
            if at_start and i == 0 and lw in ("wins", "kills", "gets", "earns", "takes", "leads"):
                return False  # "&&1 wins!": nome de jogador + verbo
            if len(lw) > 2 and lw.endswith("s") and not lw.endswith("'s") and lw not in _NOT_PLURAL_WORDS:
                return True
            if at_start and i == 0 and lw in _NOT_PLURAL_WORDS:
                return False
        return False

    def protected_terms_for_mt(self, ambiguous_only=False):
        """Termos protegidos (mais longos primeiro). ambiguous_only: só os que são palavras comuns em inglês."""
        cache_key = "_mt_terms_amb" if ambiguous_only else "_mt_terms_all"
        cached = getattr(self, cache_key, None)
        if cached is None:
            all_terms = {t for t in self.sorted_glossary} | set(GAME_EXTRA_PROTECTED_NAMES)
            all_terms -= {"Task Force 141"}  # tradução fixa (mw2_correcoes.FIXED_NAMES)
            if ambiguous_only:
                all_terms = {t for t in all_terms if t.lower() in AMBIGUOUS_NAME_WORDS} | set(BRAND_NAMES)
            else:
                # No DeepL o "Pro" protegido saía do lugar ("Pro de Condicionamento Extremo", "ReconPro"),
                # e ele já mantém o sufixo sozinho
                all_terms = (all_terms - GOOGLE_ONLY_PROTECTED) | set(BRAND_NAMES)
            cached = sorted(all_terms, key=len, reverse=True)
            setattr(self, cache_key, cached)
        return cached

    # Palavras curtas de verdade (português e inglês): grudadas no marcador são palavra, não sobra da IA
    _SHORT_WORDS = {
        "a", "e", "o", "é", "à", "as", "os", "em", "no", "na", "do", "da", "de", "se", "um", "ao", "eu", "me", "te",
        "lá", "já", "só", "há", "ou", "ti", "vá", "dê", "nó", "is", "in", "to", "of", "on", "at", "it", "an", "by",
        "or", "if", "up", "x", "we", "he", "be", "do", "go", "my", "so", "no", "us",
    }

    @classmethod
    def _drop_glued_letters(cls, work, sent, src_had_space):
        """Letras grudadas logo depois do marcador ("Pricem", "Expulsar &&1a?") somem. Se forem uma palavra
        curta de verdade ("Semtex<x>to a teammate", "&&1of &&2") e o original tinha espaço ali, só volta o espaço."""
        def repl(m):
            letters, nxt = m.group(2), m.group(3)
            if nxt and nxt.isspace() and letters.lower() in cls._SHORT_WORDS:
                return m.group(1) + (" " if src_had_space else "") + letters
            return m.group(1)
        return re.sub("(" + re.escape(sent) + r")([a-zà-ÿ]{1,2})(?=([\s,.;:!?]|$))", repl, work)

    def _unmask_segment(self, translated_text, token_map):
        work = translated_text
        # DeepL: <x id="N">...</x> -> sentinela (o conteúdo original volta pelo token_map)
        work = re.sub(r'<x\s+id="(\d+)"\s*>.*?</x>', lambda m: f"\x02{m.group(1)}\x03", work, flags=re.IGNORECASE | re.DOTALL)
        work = re.sub(r'<x\s+id="(\d+)"\s*/>', lambda m: f"\x02{m.group(1)}\x03", work, flags=re.IGNORECASE)
        work = re.sub(r'</?x>', '', work, flags=re.IGNORECASE)
        work = html.unescape(work)
        # O DeepL deixa o artigo pela metade antes do nome ("esconderijo d<x>Volk</x>"): "de Volk"
        work = re.sub(r"(?<![A-Za-zÀ-ÿ'’])([Dd])[ \t]*(?=\x02(\d+)\x03)",
                      lambda m: m.group(0) if int(m.group(2)) >= len(token_map)
                      or token_map[int(m.group(2))].get("ws_before") is not None
                      or token_map[int(m.group(2))].get("standin")
                      # (sigla: "o QG d<x>GIGN</x>" -> "do GIGN"; nome de pessoa: "de Volk")
                      else m.group(1) + ("o " if re.fullmatch(r"[A-Z]{3,}", token_map[int(m.group(2))]["raw"])
                                         else "e "), work)
        # O Google às vezes põe vírgula entre dois marcadores; só some se o original não tinha a vírgula
        # ("Overlord, Granite Team is down" continua com ela)
        def _comma_between(m):
            i = int(m.group(2))
            if i < len(token_map) and token_map[i].get("src_next") == ",":
                return m.group(0)
            return f"{m.group(1)} {m.group(3)}"
        work = re.sub(r'(CODTK(\d+)X)\s*,\s*(CODTK\d+X)', _comma_between, work)

        # ...e o contrário: a IA tira a vírgula entre dois nomes ("Soap, Yuri, best get on your way" ->
        # "<x>Soap</x><x>Yuri</x>, é melhor..."), e os nomes saíam colados ("SoapYuri"). Medição real de 02/12/2026
        def _lost_comma(m):
            i = int(m.group(2) or m.group(3))
            info = token_map[i] if i < len(token_map) else {}
            if info.get("ws_before") is None and info.get("src_next") == ",":
                return f"{m.group(1)}, {m.group(4)}"
            return m.group(0)
        work = re.sub(r'((?:\x02(\d+)\x03)|(?:CODTK(\d+)X))[ \t]*((?:\x02\d+\x03)|(?:CODTK\d+X))', _lost_comma, work)

        # O Google às vezes põe vírgula entre dois marcadores; só some se o original não tinha a vírgula
        # ("Overlord, Granite Team is down" continua com ela)
        def _comma_between(m):
            i = int(m.group(2))
            if i < len(token_map) and token_map[i].get("src_next") == ",":
                return m.group(0)
            return f"{m.group(1)} {m.group(3)}"
        work = re.sub(r'(CODTK(\d+)X)\s*,\s*(CODTK\d+X)', _comma_between, work)

        for idx in range(len(token_map) - 1, -1, -1):
            info = token_map[idx]
            raw_val = info["raw"]
            if info.get("standin"):
                # Contagem enviada como número: o número volta a ser o marcador (&&1 / %d)
                if info.get("plural_paren"):
                    def _paren(m, r=raw_val):
                        word = m.group(2)
                        if word.lower().endswith("es") and word[:-2][-1:].lower() in ("r", "z", "l", "s"):
                            word = word[:-2] + "(es)"
                        elif word.lower().endswith("s"):
                            word = word[:-1] + "(s)"
                        return r + m.group(1) + word
                    new = re.sub(r"(?<![\d.,])" + info["standin"] + r"(\s+)([A-Za-zÀ-ÿ]+)", _paren, work, count=1)
                    if new != work:
                        work = new
                        continue
                work = re.sub(r"(?<![\d.,])" + info["standin"] + r"(?![\d])", lambda _m, r=raw_val: r, work, count=1)
                continue
            # O Google às vezes devolve "CODTK0X." com um ponto a mais; mas se no inglês o termo era
            # seguido de ponto (fim de frase: "Captain Price. I have..."), esse ponto é legítimo e fica.
            # Só é artefato o ponto seguido de vírgula ou de palavra minúscula: "CODTK0X. Depois" pode ser o fim
            # legítimo de uma frase em que a IA levou o nome para o fim
            dot_artifact = "" if info.get("src_next") == "." else r'(?:\.(?=,|(?-i:\s+[a-zà-ÿ])))?'
            # Marcador do Google ("CODTK0X", "codtk 0 x") -> a mesma sentinela do DeepL: o resto é igual nos dois
            sent = f"\x02{idx}\x03"
            work = re.sub(rf'codtk\s*{idx}\s*x' + dot_artifact, lambda _m: sent, work, flags=re.IGNORECASE)
            if info.get("ws_before") is not None:
                # Código do jogo: restaura o espaçamento que existia em volta dele no texto original
                # O DeepL às vezes gruda letras no parâmetro ("Kick &&1?" -> "Expulsar &&1a?", "Chute &&1e?")
                if re.fullmatch(r"&&\d+|%[sdi]", raw_val) and not info.get("src_next_alpha"):
                    work = self._drop_glued_letters(work, f"\x02{idx}\x03", bool(info.get("ws_after")))

                def _restore(m, info=info, raw_val=raw_val):
                    at_start = m.start() == 0
                    at_end = m.end() == len(m.string)
                    before = info["ws_before"] if not at_start else ""
                    # Código que abria o texto e a IA levou para depois de uma palavra
                    # ("^3F1^7 Toggle Controls" -> "Controles de alternância^3F1^7"): separa com espaço
                    if (not before and not at_start and info["ws_after"]
                            and "src_prev_alnum" in info and not info["src_prev_alnum"]
                            and m.string[m.start() - 1].isalnum()
                            and not m.string[:m.start()].endswith("\\n") and raw_val != "\\n"):
                        before = " "
                    next_ch = "" if at_end else m.string[m.end()]
                    after = info["ws_after"] if (not at_end and next_ch not in ",.;:!?") else ""
                    return before + raw_val + after
                work = re.sub(r'[ \t]*\x02' + str(idx) + r'\x03[ \t]*', _restore, work)
            else:
                src_next = info.get("src_next", "")
                # Tudo é feito em volta do marcador (único), nunca no texto todo: antes "Prova" virava "Pro"
                # quando "Pro" era termo, e "Proteção" podia ganhar espaço
                # A IA às vezes gruda letras no termo protegido ("Captain Price</x>m" -> "Pricem")
                if not src_next.isalpha():
                    work = self._drop_glued_letters(work, sent, info.get("src_next_ws"))
                # ...ou tira o espaço depois dele ("EMP<x>the" -> "EMPthe", "Entendido.We've", "Juggernaut+&&1")
                if info.get("src_next_ws"):
                    work = re.sub(r"(" + sent + r")(?=[^\s,.;:!?)\]}…/'\"”’»%\x02])", r"\1 ", work)
                # ...ou cola o termo na palavra de antes ("for <x>Granite</x>" -> "forGranite", "ReconPro")
                if info.get("src_prev_ws"):
                    # (qualquer caractere antes, menos espaço, abertura de aspas/parênteses, hífen e código de cor)
                    work = re.sub(r"(?<=\S)(?<!\^\d)(?<![(\[\"'“‘«\-\x02\x03])" + sent, " " + sent, work)
                work = work.replace(sent, raw_val)
                esc = re.escape(raw_val)
                # ...ou troca a vírgula depois do nome por dois-pontos ("Price, um dia" -> "Price: um dia")
                if src_next == ",":
                    def _comma(m, raw_val=raw_val):
                        nxt = m.group(1)
                        return f"{raw_val}, " + (nxt.lower() if nxt.isupper() else nxt)
                    work = re.sub(esc + r'\s*:\s+(\w)', _comma, work)

            if info["no_space_before"]:
                work = re.sub(r'([:/\-\"])\s+' + re.escape(raw_val), lambda m: m.group(1) + raw_val, work)

            if info["no_space_after"]:
                # Só remove ESPAÇO antes da pontuação (antes também comia reticências: "Makarov..." -> "Makarov.")
                work = re.sub(re.escape(raw_val) + r'\s+([,.:;!?])', lambda m: raw_val + m.group(1), work)

        work = re.sub(r'(\[\{[^\}]+\}\]\s*\^\d)([A-Za-zÀ-ÿ])', r'\1 \2', work)
        # "^3 Price" -> "^3Price" (cor colada no nome), mas NUNCA depois de um botão/parâmetro:
        # "^3[{+melee}]^7 para" precisa manter o espaço (senão o jogo mostra "[V]para").
        work = re.sub(r'(?<![\]\d])(\^[0-9])\s+(?=[A-Za-zÀ-ÿ])', r'\1', work)
        # ...a não ser que, no original, o código terminado em cor tivesse espaço depois
        # ("Press ^3 [{+actionslot 4}] ^7 to equip" -> "...] ^7 para", e não "^7para")
        for info in token_map:
            if info.get("ws_after") and re.search(r"\^\d$", info["raw"]):
                work = re.sub(re.escape(info["raw"]) + r"(?=[A-Za-zÀ-ÿ])",
                              lambda _m, r=info["raw"], w=info["ws_after"]: r + w, work)

        return self._post_clean_text(work, apply_overrides=False)

    # Travessões Unicode -> hífen ASCII (implementação em studio_common.normalize_dashes)
    _normalize_dashes = staticmethod(normalize_dashes)

    def _post_clean_text(self, text, ref_id=None, apply_overrides=False):
        out = self._normalize_dashes(_INVISIBLE_CHARS_RE.sub("", text))
        if apply_overrides and ref_id and ref_id in DEEP_KEY_OVERRIDES:
            out = self._normalize_dashes(DEEP_KEY_OVERRIDES[ref_id])

        if out in POST_REPAIR_EXACT_VALUES:
            return self._normalize_dashes(POST_REPAIR_EXACT_VALUES[out])

        for rx, repl in POST_REPAIR_REGEXES:
            out = rx.sub(repl, out)

        if ref_id and ref_id.startswith("SO_SURVIVAL_CHAOS_") and "Pressione [{+activate}]" in out:
            out = out.replace("Pressione [{+activate}]", "Pressione ^3[{+activate}]^7")

        if out in POST_REPAIR_EXACT_VALUES:
            return self._normalize_dashes(POST_REPAIR_EXACT_VALUES[out])

        return self._normalize_dashes(fix_portuguese(out))

    # =========================================================================
    # GLOSSÁRIO DO DEEPL (termos forçados com concordância correta)
    # =========================================================================
    def open_deepl_glossary_file(self):
        """Abre (criando, se preciso) o glossario_deepl.tsv para edição no Bloco de Notas."""
        if not os.path.isfile(self.deepl_glossary_file):
            with open(self.deepl_glossary_file, "w", encoding="utf-8") as f:
                f.write(DEFAULT_DEEPL_GLOSSARY_TSV)
        if os.name == "nt":
            os.startfile(self.deepl_glossary_file)
        else:
            messagebox.showinfo("Glossário DeepL", f"Edite o arquivo:\n{self.deepl_glossary_file}")

    def _load_deepl_glossary_entries(self):
        """Lê o glossario_deepl.tsv: uma linha por termo, 'inglês<TAB>português'. Linhas com # são comentários."""
        path = self.deepl_glossary_file
        if not os.path.isfile(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write(DEFAULT_DEEPL_GLOSSARY_TSV)
        # Arquivo criado por uma versão antiga: os termos daquela versão que mudaram de tradução seguem o padrão novo
        entries, seen = [], set()

        def add(src, tgt):
            src, tgt = (src or "").strip(), (tgt or "").strip()
            if src and tgt and "\t" not in src + tgt and src.lower() not in seen:
                seen.add(src.lower())
                entries.append((src, tgt))

        for line in read_text_any_encoding(path).splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "\t" not in line:
                continue
            src, tgt = line.split("\t", 1)
            if OLD_GLOSSARY_DEFAULTS.get(src.strip()) != tgt.strip():
                add(src, tgt)
        for src, tgt in DEEPL_GLOSSARY_DEFAULT:
            add(src, tgt)
        return entries

    def _get_deepl_glossary_id(self, key, base_url):
        """Devolve o ID do glossário no DeepL, criando/recriando quando o arquivo .tsv muda.

        Em caso de falha (ex.: par de idiomas sem suporte no plano), traduz sem glossário e avisa uma vez."""
        if not self.use_deepl_glossary_var.get():
            return None
        with self._deepl_glossary_lock:
            try:
                entries = self._load_deepl_glossary_entries()
            except Exception as e:
                logging.error(f"Falha ao ler o glossário DeepL: {e}")
                return None
            if not entries:
                return None
            tsv = "\n".join(f"{s}\t{t}" for s, t in entries)
            sig = hashlib.sha1((base_url + "\n" + key[-6:] + "\n" + tsv).encode("utf-8")).hexdigest()
            cache = self.deepl_glossary_cache or {}
            if cache.get("hash") == sig and cache.get("id"):
                return cache["id"]
            if getattr(self, "_deepl_glossary_failed_sig", None) == sig:
                return None

            headers = {
                "Authorization": f"DeepL-Auth-Key {key}",
                "Content-Type": "application/json",
                "User-Agent": "MW2TranslationStudio/1.0",
            }
            body = json.dumps({
                "name": DEEPL_GLOSSARY_NAME,
                "source_lang": "en",
                "target_lang": "pt",
                "entries": tsv,
                "entries_format": "tsv",
            }).encode("utf-8")
            opener = self._get_deepl_opener()

            def _create():
                req = urllib.request.Request(f"{base_url}/v2/glossaries", data=body, headers=headers, method="POST")
                with opener.open(req, timeout=25) as resp:
                    gid = json.loads(resp.read().decode("utf-8")).get("glossary_id")
                if not gid:
                    raise RuntimeError("resposta sem glossary_id")
                return gid

            try:
                try:
                    new_id = _create()
                except urllib.error.HTTPError as he:
                    detail = he.read().decode("utf-8", errors="replace")
                    if he.code in (400, 403, 456) and "too many glossaries" in detail.lower():
                        # Plano Free: 1 glossário por conta. Remove só glossários criados pelos Studios
                        # (STUDIO_GLOSSARY_NAMES) — nunca toca nos glossários do usuário.
                        if self._delete_studio_glossaries(base_url, headers, opener) > 0:
                            new_id = _create()
                        else:
                            raise RuntimeError(
                                "a conta já atingiu o limite de glossários com glossários que não são do Studio "
                                f"({detail})")
                    else:
                        raise RuntimeError(f"HTTP {he.code}: {detail}")
            except Exception as e:
                detail = str(e)
                logging.error(f"Não foi possível criar o glossário DeepL: {detail}")
                self._deepl_glossary_failed_sig = sig
                if not self._deepl_glossary_warned:
                    self._deepl_glossary_warned = True
                    self.root.after(0, lambda d=detail: messagebox.showwarning(
                        "Glossário DeepL",
                        "Não foi possível criar o glossário no DeepL; a tradução continua SEM glossário.\n\n"
                        f"Detalhe: {d[:300]}"
                    ))
                return None

            old_id = cache.get("id")
            if old_id and cache.get("base_url") == base_url:
                try:  # remove o glossário antigo para não acumular na conta
                    del_req = urllib.request.Request(f"{base_url}/v2/glossaries/{old_id}", headers=headers, method="DELETE")
                    opener.open(del_req, timeout=15).close()
                except Exception as e:
                    logging.error(f"Não foi possível apagar o glossário DeepL antigo {old_id}: {e}")
            self.deepl_glossary_cache = {"hash": sig, "id": new_id, "base_url": base_url, "terms": len(entries)}
            self.root.after(0, self._mark_dirty, True)
            return new_id

    def _delete_studio_glossaries(self, base_url, headers, opener):
        """Apaga glossários da conta criados pelos Studios (MW1/MW2/MW3). Devolve quantos foram apagados."""
        deleted = 0
        try:
            req = urllib.request.Request(f"{base_url}/v2/glossaries", headers=headers, method="GET")
            with opener.open(req, timeout=20) as resp:
                items = json.loads(resp.read().decode("utf-8")).get("glossaries", [])
        except Exception as e:
            logging.error(f"Não foi possível listar os glossários do DeepL: {e}")
            return 0
        for g in items:
            if g.get("name") not in STUDIO_GLOSSARY_NAMES:
                continue
            try:
                del_req = urllib.request.Request(
                    f"{base_url}/v2/glossaries/{g['glossary_id']}", headers=headers, method="DELETE")
                opener.open(del_req, timeout=15).close()
                deleted += 1
            except Exception as e:
                logging.error(f"Não foi possível apagar o glossário {g.get('glossary_id')}: {e}")
        return deleted

    @staticmethod
    def _retry_after_seconds(http_err, limit=20):
        """Espera pedida pelo servidor no cabeçalho Retry-After (em segundos), ou 0 quando não há."""
        try:
            return min(limit, max(0, int((http_err.headers or {}).get("Retry-After", 0))))
        except (TypeError, ValueError):
            return 0

    def _renew_deepl_glossary(self, key, base_url, dead_id, allow=True):
        """O glossário 'dead_id' não existe mais: esquece esse ID e cria outro (allow=False: segue sem glossário).
        Se outro lote já recriou, só devolve o novo."""
        with self._deepl_glossary_lock:
            if (self.deepl_glossary_cache or {}).get("id") == dead_id:
                self.deepl_glossary_cache = {}
        return self._get_deepl_glossary_id(key, base_url) if allow else None

    def _translate_via_deepl_api(self, texts_list, context=None):
        key = self.deepl_key_var.get().strip()
        if not key:
            raise ValueError(
                "A chave da API DeepL está vazia! Digite sua chave no campo 'DeepL API Key' na barra superior "
                "ou mude o Provedor de Tradução para 'Google Tradutor'."
            )

        clean_key = key.strip()
        base_url = self._get_deepl_base_url(clean_key)
        url = f"{base_url}/v2/translate"

        payload = {
            "text": texts_list,
            "source_lang": "EN",
            "target_lang": "PT-BR",
            "preserve_formatting": True,
            "tag_handling": "xml",
            "ignore_tags": ["x"]
        }
        # Qualidade/contexto: 'context' não é cobrado. Sem 'formality': o teste real mostrou que
        # 'prefer_less' gerava formas como "como quiseres"/"Tenta"/"Não confia", fora do padrão das
        # legendas oficiais. Se o plano recusar algum campo opcional, a requisição é refeita sem ele.
        if not getattr(self, "_deepl_basic_mode", False):
            payload["model_type"] = "prefer_quality_optimized"
            if context:
                payload["context"] = context
                if not getattr(self, "_deepl_no_instructions", False):
                    payload["custom_instructions"] = list(
                        MT_UI_INSTRUCTIONS if context.startswith(MT_UI_CONTEXT) else MT_DIALOGUE_INSTRUCTIONS)
        glossary_id = self._get_deepl_glossary_id(clean_key, base_url)
        if glossary_id:
            payload["glossary_id"] = glossary_id

        opener = self._get_deepl_opener()
        # Servidor ocupado (429/5xx): até 5 tentativas com espera crescente; queda de conexão: 3.
        # Refazer sem um parâmetro recusado não gasta tentativa.
        max_attempts, max_net_attempts = 5, 3
        last_err = None
        glossary_renewed = False

        attempt = -1
        while attempt < max_attempts - 1:
            attempt += 1
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"DeepL-Auth-Key {clean_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "MW2TranslationStudio/1.0"
                },
                method="POST"
            )
            try:
                with opener.open(req, timeout=25) as resp:
                    raw_data = resp.read()
                data = json.loads(raw_data.decode("utf-8"))
                translations = data.get("translations", [])
                return [t.get("text", "").strip() for t in translations]

            except urllib.error.HTTPError as he:
                err_detail = he.read().decode("utf-8", errors="replace")
                if he.code == 400 and "custom_instructions" in payload and "instruction" in err_detail.lower():
                    logging.error(f"DeepL recusou as instruções personalizadas: {err_detail}")
                    self._deepl_no_instructions = True
                    payload.pop("custom_instructions", None)
                    attempt -= 1
                    continue
                optional = [k for k in ("model_type", "formality", "context", "custom_instructions") if k in payload]
                if he.code == 400 and optional and any(k in err_detail.lower() for k in optional + ["model", "formal"]):
                    # Plano/idioma sem suporte a um parâmetro opcional: segue no modo básico
                    logging.error(f"DeepL recusou parâmetro opcional ({err_detail}); usando requisição básica.")
                    self._deepl_basic_mode = True
                    for k in optional:
                        payload.pop(k, None)
                    attempt -= 1
                    continue
                if "glossary_id" in payload and he.code in (400, 404) and "glossar" in err_detail.lower():
                    # Glossário apagado no DeepL (no plano Free, o Studio do MW1/MW3 usa a mesma vaga): recria e
                    # repete. Antes esta tradução saía SEM glossário (log de 23/12/2026)
                    logging.error(f"DeepL recusou o glossário ({he.code}): {err_detail}")
                    new_id = self._renew_deepl_glossary(clean_key, base_url, payload.pop("glossary_id"),
                                                        allow=not glossary_renewed)
                    glossary_renewed = True
                    if new_id:
                        payload["glossary_id"] = new_id
                    attempt -= 1
                    continue
                if he.code == 403:
                    raise RuntimeError("Erro 403 no DeepL: Chave de API inválida! Verifique sua DeepL API Key.")
                elif he.code == 456:
                    raise RuntimeError("Erro 456 no DeepL: Limite mensal de caracteres atingido na sua conta!")
                elif he.code in (429, 500, 502, 503, 504):
                    last_err = f"Servidores DeepL ocupados/instáveis (HTTP {he.code})"
                    if attempt < max_attempts - 1:
                        time.sleep(self._retry_after_seconds(he) or 1.5 * 2 ** attempt)
                        continue
                    raise RuntimeError(last_err)
                else:
                    raise RuntimeError(f"Erro HTTP {he.code} no DeepL: {err_detail}")

            # (ConnectionError/HTTPException: a conexão caiu no meio da resposta)
            except (urllib.error.URLError, TimeoutError, ssl.SSLError, ConnectionError,
                    http.client.HTTPException) as net_err:
                last_err = f"Oscilação de conexão ({net_err})"
                if attempt < max_net_attempts - 1:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                raise RuntimeError(f"Falha de conexão com a API DeepL: {last_err}")
            except Exception as e:
                raise RuntimeError(f"Erro inesperado ao consultar DeepL: {e}")

        # Todas as tentativas terminaram em "tentar de novo" (ex.: servidor ocupado, depois parâmetro e glossário
        # recusados). Antes a função devolvia None e a tradução quebrava com um erro confuso.
        raise RuntimeError(
            f"O DeepL não respondeu após {max_attempts} tentativas"
            + (f" ({last_err})" if last_err else "") + ". Tente novamente em instantes."
        )

    def _translate_via_endpoint_gtx(self, text, ua):
        url = (
            "https://translate.googleapis.com/translate_a/single?"
            f"client=gtx&sl=en&tl=pt&dt=t&q={urllib.parse.quote(text)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return "".join([part[0] for part in data[0] if part and part[0]]).strip()

    def _translate_via_endpoint_clients5(self, text, ua):
        url = (
            "https://clients5.google.com/translate_a/t?"
            f"client=dict-chrome-ex&sl=en&tl=pt&q={urllib.parse.quote(text)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if isinstance(data, list):
            if data and isinstance(data[0], list):
                return "".join([seg[0] for seg in data if isinstance(seg, list) and seg]).strip()
            if data and isinstance(data[0], str):
                return data[0].strip()
        elif isinstance(data, dict) and "sentences" in data:
            return "".join([s.get("trans", "") for s in data["sentences"]]).strip()
        raise ValueError("Formato inesperado no endpoint clients5")

    def _translate_via_endpoint_mobile(self, text, ua):
        url = f"https://translate.google.com/m?sl=en&tl=pt&hl=pt-BR&q={urllib.parse.quote(text)}"
        req = urllib.request.Request(url, headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=12) as resp:
            page = resp.read().decode("utf-8", errors="replace")
        m = re.search(r'<div class="result-container">(.*?)</div>', page, flags=re.DOTALL)
        if m:
            return html.unescape(m.group(1)).strip()
        raise ValueError("Não foi possível extrair tradução da página mobile")

    def _google_translate_resilient(self, text_to_translate):
        if HAS_DEEP_TRANSLATOR:
            try:
                res = GoogleTranslator(source="en", target="pt").translate(text_to_translate)
                if res:
                    return res.strip()
            except Exception:
                pass

        endpoints = [
            self._translate_via_endpoint_clients5,
            self._translate_via_endpoint_mobile,
            self._translate_via_endpoint_gtx
        ]

        last_err = None
        for attempt in range(3):
            ua = random.choice(USER_AGENTS)
            for ep_fn in endpoints:
                try:
                    res = ep_fn(text_to_translate, ua)
                    if res:
                        return res
                except Exception as e:
                    last_err = e
                    time.sleep(0.25)
            time.sleep(1.5 * (attempt + 1))

        raise RuntimeError(f"Servidores Google ocupados no momento ({last_err}). Tente novamente ou mude para DeepL.")

    def translate_preserving_cod_tokens(self, en_text, context_lines=None, ref_id=None, kind=None):
        """Uma linha só (botão Traduzir da linha): mesmo caminho do lote, com a chave para o contexto certo,
        as traduções revisadas e os nomes conhecidos."""
        if not en_text or not en_text.strip():
            return ""
        return self.translate_batch_chunk_preserving_tokens(
            [en_text], context_lines=context_lines, ref_ids=[ref_id] if ref_id else None, kind=kind)[0]

    # ------------------------------------------------------------------ contexto
    @staticmethod
    def _speakers_in(text):
        return [s.strip() for s in _SPEAKER_RE.findall(text or "")]

    @staticmethod
    def _plain_line_for_context(text):
        """'^2Price: ^7Move!\\nGo!' -> 'Price: Move! Go!' (sem códigos, para o contexto do DeepL)."""
        t = (text or "").replace("\\n", " ").replace('\\"', '"')
        t = COD_TOKEN_RE.sub("", t)
        t = _ICON_RE.sub("", CR_BUTTON_GLYPH_RE.sub("", t))
        return re.sub(r"\s+", " ", t).strip()

    @staticmethod
    def _text_kind(texts, ref_ids=None):
        """'dialogue' (falas), 'ui' (menus, multijogador, armas, sistema) ou 'game' (objetivos, dicas)."""
        refs = [r for r in (ref_ids or []) if r]
        if any(r.startswith(_DIALOGUE_KEY_PREFIXES) for r in refs) or any(_SPEAKER_RE.search(t or "") for t in texts):
            return "dialogue"
        if refs and sum(1 for r in refs if r.startswith(_UI_KEY_PREFIXES)) * 2 > len(refs):
            return "ui"
        return "game" if refs else "dialogue"

    def _build_deepl_context(self, texts, context_lines=None, max_chars=3000, kind="dialogue"):
        """Contexto enviado no parâmetro 'context' do DeepL (não é traduzido e não é cobrado)."""
        parts = [MT_UI_CONTEXT if kind == "ui" else MT_GAME_CONTEXT]
        speakers = []
        for t in list(texts) + list(context_lines or []):
            for s in self._speakers_in(t):
                if s not in speakers:
                    speakers.append(s)
        if speakers:
            parts.append("Speakers in this scene: " + ", ".join(speakers[:12]) + ".")
        scene = []
        for t in list(context_lines or []) + [t for t in texts if t not in (context_lines or [])]:
            p = self._plain_line_for_context(t)
            if p and p not in scene:
                scene.append(p)
        if kind == "game":
            parts.append("These lines are mission objectives, button hints and on-screen messages, not dialogue: "
                         "use the imperative with 'você' (Siga, Pressione, Destrua).")
        if len(scene) > 1:
            title = ("Nearby strings of the same file, in order (for reference only):\n" if kind != "dialogue"
                     else "Lines of the same scene, in order (for reference only):\n")
            parts.append(title + "\n".join(scene))
        ctx = "\n".join(parts)
        return ctx[:max_chars]

    # -------------------------------------------------------- quebras de linha
    @staticmethod
    def _group_line_parts(en_text):
        """Divide o texto nos '\\n' literais. Só junta dois pedaços quando o de baixo CONTINUA a frase
        (começa com letra minúscula), ex.: 'to automatically\\nswitch to a target'.

        Linhas que começam com maiúscula ficam separadas e mantêm a quebra exatamente onde estava
        (ex.: o título 'OPERATIONAL INTEL\\nPredator Drone kills...' — antes título e frase eram juntados e a
        quebra ia parar no meio da frase). Nos pedaços juntados, o '\\n' continua no texto, na posição
        original, e é protegido como código na tradução.
        Devolve [(texto, quebras_internas)], com '' para linhas vazias."""
        raw_parts = en_text.split(r"\n")
        groups = []
        for part in raw_parts:
            if groups and part.strip():
                # Linhas vazias no meio da frase ("it's only a\n\n matter of time") também entram no pedaço:
                # antes cada metade ia sozinha para a IA, que repetia palavras ("é só uma\n\n é só uma questão")
                n_empty = 0
                while n_empty < len(groups) and not groups[-1 - n_empty][0].strip():
                    n_empty += 1
                if n_empty < len(groups):
                    base = groups[-1 - n_empty]
                    prev = base[0].rstrip()
                    continues_sentence = bool(re.match(r"\s*[a-zà-ÿ]", part))
                    if continues_sentence and not re.search(r"[.!?…:\"”)\]]$", prev):
                        empties = [g[0] for g in groups[len(groups) - n_empty:]]
                        merged = "\\n".join([base[0]] + empties + [part])
                        del groups[len(groups) - n_empty - 1:]
                        groups.append((merged, base[1] + n_empty + 1))
                        continue
            groups.append((part, 0))
        return groups

    # ("all", "both", "no"...: "take all\nweapons" -> "pegue todas as\narmas" mantém o "as")
    _DETERMINERS_EN = {"the", "a", "an", "this", "that", "these", "those", "my", "your", "his", "her",
                       "its", "our", "their", "some", "any", "every", "each", "all", "both", "no", "another",
                       "other", "such", "what", "which", "whose", "several", "many", "few", "more", "most"}
    _ARTICLE_PT_RE = r"\s+(?:o|a|os|as|um|uma|uns|umas)\s*"

    @classmethod
    def _drop_invented_articles(cls, src_body, out_body):
        """O Google trata os marcadores (quebra de linha, botões, &&1) como substantivos e põe artigo antes:
        "mudar automaticamente o\\npara um alvo", "Pressione o ^3[{+activate}]^7".
        Remove o artigo antes do marcador quando, no inglês, a palavra antes do mesmo marcador NÃO era
        artigo/determinante ("grab the\\nrifle" -> "pegue o\\nfuzil" continua com o artigo)."""
        def prev_word(text, pos):
            return (re.findall(r"[A-Za-z']+", text[:pos])[-1:] or [""])[0].lower()

        # 1) quebras de linha, uma a uma (cada \n tem a sua palavra anterior no inglês)
        src_prev = [prev_word(src_body, m.start()) for m in re.finditer(r"\\n", src_body)]
        pieces = out_body.split("\\n")
        for i in range(min(len(pieces) - 1, len(src_prev))):
            if src_prev[i] not in cls._DETERMINERS_EN:
                pieces[i] = re.sub(cls._ARTICLE_PT_RE + r"$", "", pieces[i], flags=re.IGNORECASE)
        out = "\\n".join(pieces)

        # 2) botões / parâmetros / códigos de cor
        seen = set()
        for m in COMBO_TOKEN_RE.finditer(src_body):
            tok = m.group(0)
            if tok in seen or not re.search(r"\[\{|&&|%", tok):
                continue  # códigos de cor sozinhos (^3) aparecem colados em palavras normais
            seen.add(tok)
            prev = prev_word(src_body, m.start())
            if prev in cls._DETERMINERS_EN:
                continue
            # "to &&1" -> "chegar a &&1": aí o "a" é preposição, não artigo inventado
            article_re = cls._ARTICLE_PT_RE if prev not in ("to", "at") else r"\s+(?:o|os|as|um|uma|uns|umas)\s*"
            out = re.sub(article_re + r"(?=" + re.escape(tok) + r")", " ", out, flags=re.IGNORECASE)
        return out

    @staticmethod
    def _align_quotes(src_body, out_body, escaped_double):
        """Faz as aspas da tradução seguirem as do original, par a par e na mesma ordem.

        • 'panic room' -> 'sala do pânico' (o DeepL trocava por “sala do pânico”, que vira "..." no jogo)
        • \\"DANGER\\" -> \\"PERIGO\\" (mantém o escape do .str)
        • aspas que NÃO existem no original (ex.: “Wreckage”) são removidas
        • espaço perdido depois da aspa ("'Soap'MacTavish") é recolocado"""
        src_styles = ["double" if m.group(1) is not None else "single" for m in _SRC_QUOTE_SPAN_RE.finditer(src_body)]
        counter = {"i": 0}

        def repl(m):
            inner = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
            i = counter["i"]
            counter["i"] += 1
            style = src_styles[i] if i < len(src_styles) else None
            if style is None and m.group(0)[0] == "'" and m.group(0)[-1] == "'":
                return m.group(0)  # apóstrofos retos ("Smoke 'em If You Got 'em"): não são aspas inventadas
            if style is None:
                quoted = inner
            elif style == "single":
                quoted = f"'{inner}'"
            else:
                q = '\\"' if escaped_double else '"'
                quoted = f"{q}{inner}{q}"
            s = m.string
            if m.start() > 0 and (s[m.start() - 1].isalnum()):
                quoted = " " + quoted
            if m.end() < len(s) and s[m.end()].isalnum():
                quoted = quoted + " "
            return quoted

        work = out_body.replace('\\"', '"')
        if src_styles or re.search(r'[“”«»"]|(?<![\wÀ-ÿ])[‘\'][^‘’\'\n]{1,80}?[’\']', work):
            work = _OUT_QUOTE_SPAN_RE.sub(repl, work)
        # apóstrofos curvos -> retos (como no texto original do jogo), a não ser que o original use o curvo
        if "’" not in src_body:
            work = work.replace("’", "'").replace("‘", "'")
        if escaped_double:
            work = re.sub(r'(?<!\\)"', r'\\"', work)
        return work

    @staticmethod
    def _align_punctuation(src_body, out_body):
        """Pontuação igual à do original:
        • ';' que não existe no inglês volta a ser ',' (o DeepL troca a vírgula entre orações por ';')
        • a pontuação final segue a do original (. ! ? :), e não se acrescenta ponto onde o original não tem."""
        src = src_body.rstrip()
        trail = out_body[len(out_body.rstrip()):]
        out = out_body.rstrip()
        if not src or not out:
            return out_body
        if (src[-1] in ".!?:" and out[-1] in ".!?:;," and out[-1] != src[-1] and not src.endswith("..")
                and not out.endswith("..")):  # "Espere..." para "Wait!" não vira "Espere..!"
            out = out[:-1] + src[-1]
        elif src[-1] not in ".!?…:;," and out[-1] == "." and not out.endswith(".."):
            out = out[:-1]
        if ";" not in src:
            out = re.sub(r"\s*;\s*", ", ", out).rstrip()
            if not src.endswith(","):  # "If you save now, " continua com a vírgula
                out = out.rstrip(",")
        return out + trail

    _SENTENCE_GAP_RE = re.compile(r"(?<=[.!?])( +)(?=[\"'¡¿A-ZÀ-Ý^(])")

    @classmethod
    def _align_sentence_spacing(cls, src_body, out_body):
        """O texto do jogo separa frases com DOIS espaços ("Move!  Now!"); a IA às vezes junta num só.
        A tradução segue o estilo que predomina no original."""
        gaps = [len(g) for g in cls._SENTENCE_GAP_RE.findall(src_body)]
        if not gaps or len(set(gaps)) > 1:
            return out_body  # original misturado: não há um estilo a seguir
        return cls._SENTENCE_GAP_RE.sub(" " * gaps[0], out_body)

    @staticmethod
    def _reinsert_breaks(text, breaks):
        """Recoloca `breaks` quebras de linha ('\\n') nos espaços mais próximos de divisões iguais do texto."""
        if breaks <= 0:
            return text
        spaces = [m.start() for m in re.finditer(r" ", text)]
        if not spaces:
            return text
        chosen = []
        for i in range(1, breaks + 1):
            target = len(text) * i / (breaks + 1)
            cand = [s for s in spaces if s not in chosen]
            if not cand:
                break
            chosen.append(min(cand, key=lambda s: abs(s - target)))
        out = list(text)
        for pos in sorted(chosen, reverse=True):
            out[pos] = "\\n"
        return "".join(out)

    def _rebuild_api_part(self, translated, tok_map, p_info, use_deepl):
        """Resposta da IA -> texto final do pedaço (códigos de volta, quebras, aspas, pontuação, espaçamento)."""
        word_color, breaks, src_body, escaped_double = p_info[4], p_info[6], p_info[7], p_info[8]
        if use_deepl:
            # Letra solta que o DeepL cola depois do nome ("Sand Bravo</x>A, atenção", "Rojas</x>o vivo")
            translated = re.sub(r"(?<=[A-Za-z]</x>)[aoAO](?![A-Za-zÀ-ÿ])", "", translated)
        unmasked = self._unmask_segment(translated, tok_map)
        if word_color:
            unmasked = self._apply_word_by_word_color(word_color, unmasked)
        unmasked = unmasked.strip()
        # Falante que a IA tirou do contexto e pôs numa fala que não tem ("Makarov: Price, um dia...")
        label = re.match(r"([A-Z][A-Za-z. ]{1,30}): +(?=\S)", unmasked)
        if label and ":" not in src_body and label.group(1).casefold() not in src_body.casefold() \
                and (label.group(1) in PROTECTED_GLOSSARY or label.group(1) in SPEAKER_NAMES
                     or label.group(1) in SPEAKER_NAMES.values()):
            unmasked = unmasked[label.end():]
        # Indicativo repetido pela IA ("Kilo 6-1, kilo Six-One, o ponto...")
        twice = re.match(r"(([A-Z][a-z]+)[ \w-]*), (?=[a-zA-Z])", unmasked)
        if twice and len(re.findall(rf"\b{twice.group(2)}\b", src_body, re.I)) == 1:
            unmasked = re.sub(rf"^([^,]+), {twice.group(2)}\b[ \w-]*, ", r"\1, ", unmasked, flags=re.I)
        # "&&1/&&2" que voltou "&&1&&2" ou "&&1 &&2"
        for a, b in re.findall(r"(&&\d+)/(&&\d+)", src_body):
            unmasked = re.sub(rf"{a} ?(?={b}(?!\d))", f"{a}/", unmasked)
        # "&&1/54 pieces" -> "&&1de 54": falta o espaço depois do código
        if not re.search(r"&&\d+[A-Za-z]", src_body):
            unmasked = re.sub(r"(&&\d+)(?=[a-zà-ÿ]{2})", r"\1 ", unmasked)
        for info in tok_map:
            if info.get("glossary_pt"):
                unmasked = fix_article(unmasked, info["raw"])
        # A quebra protegida volta no ponto correspondente; só se a IA a perder é que ela é
        # recolocada pelo tamanho do texto (último recurso)
        missing_breaks = breaks - unmasked.count("\\n")
        if missing_breaks > 0:
            unmasked = self._reinsert_breaks(unmasked, missing_breaks)
        # Só o Google inventa artigo antes de marcador ("Pressione o ^3[{+activate}]^7");
        # no DeepL o "a" antes do código costuma ser preposição legítima ("concedidos a &&1")
        if not use_deepl:
            unmasked = self._drop_invented_articles(src_body, unmasked)
        unmasked = self._align_quotes(src_body, unmasked, escaped_double)
        unmasked = self._align_punctuation(src_body, unmasked)
        # Espaços duplos no meio da frase que o original não tem ("Second  floor"): viram um só.
        # (os dois espaços entre frases são tratados abaixo, e espaços em volta de códigos já vieram certos)
        if not re.search(r"(?<![.!?:])  ", src_body):
            unmasked = re.sub(r"(?<=[^\s.!?:]) {2,}(?=\S)", " ", unmasked)
        if not re.search(r"  (?=[a-zà-ÿ])", src_body):  # "A.O.  is", "follow:  Seven"
            unmasked = re.sub(r"(?<=[.!?:]) {2,}(?=[a-zà-ÿ])", " ", unmasked)
        if "   " not in src_body:
            unmasked = re.sub(r" {3,}", "  ", unmasked)
        # Original todo em CAIXA ALTA: a tradução também ("VOTE PARA Pular", "LONDRES, Reino Unido")
        plain_src = COD_TOKEN_RE.sub("", src_body).replace("\\n", " ")
        if len(re.findall(r"[A-Z]", plain_src)) > 3 and plain_src.isupper():
            unmasked = upper_preserving_tokens(unmasked)
        return self._align_sentence_spacing(src_body, unmasked)

    _GAME_CODE_RE = re.compile(r"\[\{[^}]+\}\]|&&\d+|%[sdiuf]|\^\d|\\n|[\ue001-\ue01f]")

    @classmethod
    def _same_game_codes(cls, src, out, ignore_colors=False):
        def codes(t):
            return collections.Counter(c for c in cls._GAME_CODE_RE.findall(t)
                                       if not (ignore_colors and c.startswith("^")))
        return codes(src) == codes(out)

    # "Nome's" seguido destas palavras é contração de "is" ("Frost's on overwatch", "Truck's not answering");
    # "'s hit"/"'s been" é "has" ("Soap's hit!" ia como "is hit" e o DeepL entendia "A novela é um sucesso!")
    _NOT_VERB_ING = {"thing", "things", "king", "wing", "ring", "string", "building", "landing", "morning", "evening",
                     "briefing", "bombing", "wedding", "ceiling", "clothing", "warning", "training", "meeting",
                     "setting", "ending", "beginning", "crossing", "opening", "feeling", "painting", "lightning",
                     "sibling", "offering", "nothing", "something", "anything", "everything", "darling"}
    _IS_AFTER_NAME_RE = re.compile(
        r"(</x>)['’]s(?=\s+(?:on|in|at|not|down|up|out|off|here|there|gone|alive|dead|clear|back|inside|outside|"
        r"behind|with|right|ok|okay|still|almost|close|mine|ours|yours|a|an|the|our|your|my)\b)", re.IGNORECASE)

    @classmethod
    def _deepl_safe_possessive(cls, masked):
        """O DeepL devolve SÓ o nome quando a frase começa com <x>Nome</x>'s ("Price's team is down." -> "Price").
        Medição real de 03/12/2026: com a contração escrita por extenso ou com "- " na frente a frase volta inteira.
        Devolve (texto, se_pôs_o_traço); o traço é tirado da resposta depois."""
        out = re.sub(r"(</x>)['’]s\s+(been|got|gotten|hit|lost)\b", lambda m: m.group(1) + (
            " has been hit" if m.group(2).lower() == "hit" else " has " + m.group(2)), masked, flags=re.IGNORECASE)
        out = cls._IS_AFTER_NAME_RE.sub(r"\1 is", out)

        def _ing(m):
            word = m.group(2)
            return m.group(0) if word.lower() in cls._NOT_VERB_ING else f"{m.group(1)} is {word}"
        out = re.sub(r"(</x>)['’]s\s+([A-Za-z]+ing)\b", _ing, out)
        if re.match(r"\s*(?:<x id=\"\d+\">[^<]*</x>\s*)+['’]s\b", out):
            return "- " + out, True
        return out, False

    def _fix_deepl_truncated(self, sent_list, got_list, ctx):
        """Rede de segurança: resposta do DeepL só com os nomes/códigos (sem nenhuma palavra), quando o inglês
        tinha palavras fora deles. Manda de novo com "- " na frente, que evita o corte."""
        def words_outside(t):
            return re.search(r"[A-Za-zÀ-ÿ]{2,}", re.sub(r"<x\s+id=\"\d+\"\s*>.*?</x>|<x[^>]*/>", " ", t or ""))
        bad = [i for i, (s, g) in enumerate(zip(sent_list, got_list)) if words_outside(s) and not words_outside(g)]
        if not bad:
            return got_list
        fixed = list(got_list)
        try:
            again = self._translate_via_deepl_api(["- " + sent_list[i] for i in bad], context=ctx)
        except Exception as e:  # noqa: BLE001 - fica a primeira resposta
            logging.error(f"Nova tentativa no DeepL (resposta cortada) falhou: {e}")
            return fixed
        for i, g in zip(bad, again):
            if words_outside(g):
                fixed[i] = g if sent_list[i].lstrip().startswith("-") else re.sub(r"^\s*-\s*", "", g)
        return fixed

    def _retry_lost_codes(self, masked, tok_map, p_info, use_deepl, first, en_texts_list, context_lines, kind):
        """Segunda tentativa para um pedaço que voltou sem algum código ([{+activate}], &&1, ^3, \\n).
        Se ainda faltar, fica a tentativa com menos códigos errados e o aviso vai para o log."""
        src_body = p_info[7]
        # Na segunda vez a contagem vai como código protegido: se a IA escreveu o número por extenso
        # ("trinta e sete"), o número-substituto nunca voltaria
        masked, tok_map = self._mask_segment(src_body, use_xml_tags=use_deepl, count_standins=False)
        try:
            if use_deepl:
                ctx = self._build_deepl_context(en_texts_list, context_lines, kind=kind)
                masked, dash_added = self._deepl_safe_possessive(masked)
                again = self._fix_deepl_truncated([masked], self._translate_via_deepl_api([masked], context=ctx), ctx)[0]
                if dash_added:
                    again = re.sub(r"^\s*-\s*", "", again)
            else:
                again = self._google_translate_resilient(masked).strip()
            second = self._rebuild_api_part(again, tok_map, p_info, use_deepl)
        except Exception as e:  # noqa: BLE001 - a primeira tentativa continua valendo
            logging.error(f"Nova tentativa de tradução falhou ({e}); mantida a primeira: {first!r}")
            return first
        ignore_colors = bool(p_info[4])  # cor palavra a palavra
        if self._same_game_codes(src_body, second, ignore_colors=ignore_colors):
            return second

        def wrong(t):
            def codes(x):
                return collections.Counter(c for c in self._GAME_CODE_RE.findall(x)
                                           if not (ignore_colors and c.startswith("^")))
            a, b = codes(src_body), codes(t)
            return sum(((a - b) + (b - a)).values())
        if not ignore_colors and not self._detect_word_by_word_color(src_body)[0]:
            try:
                third = self._translate_between_codes(src_body, use_deepl, kind)
                if self._same_game_codes(src_body, third):
                    return third.replace('"', '\\"') if p_info[8] else third
            except Exception as e:  # noqa: BLE001 - ficam as duas tentativas anteriores
                logging.error(f"Tradução entre os códigos falhou: {e}")
        best = min((first, second), key=wrong)
        logging.error(f"Códigos do jogo diferentes do original após 2 tentativas: {src_body!r} -> {best!r}")
        return best

    def _name_lost(self, tok_map, out):
        """Nome próprio protegido (Yuri, Metal 0-1) que a IA tirou da frase: "Yuri, this way!" -> "Entendido, por
        aqui!". Medição real de 23/12/2026."""
        return any(t.get("ws_before") is None and not t.get("standin") and not t.get("glossary_pt")
                   and re.match(r"[A-Z]", t["raw"]) and t["raw"].casefold() not in out.casefold() for t in tok_map)

    @staticmethod
    def _came_untranslated(src_body, out):
        return came_back_in_english(src_body, out) or untranslated_ui(src_body, out)

    def _retry_bad_answer(self, tok_map, p_info, use_deepl, first):
        """Resposta sem o nome de alguém, ou devolvida em inglês: traduz o pedaço de novo, sozinho e sem contexto
        nem instruções. Fica a primeira se a segunda não for melhor."""
        src_body = p_info[7]
        try:
            masked, tok_map2 = self._mask_segment(src_body, use_xml_tags=use_deepl, count_standins=False)
            if use_deepl:
                masked, dash_added = self._deepl_safe_possessive(masked)
                again = self._translate_via_deepl_api([masked], context=None)[0]
                if dash_added:
                    again = re.sub(r"^\s*-\s*", "", again)
            else:
                again = self._google_translate_resilient(masked).strip()
                if self._came_untranslated(src_body, self._unmask_segment(again, tok_map2)):
                    # O Google repete a mesma resposta para a mesma frase; em minúsculas ele traduz
                    low = re.sub(r"CODTK\d+X|[^\W\d_]+", lambda w: w.group(0) if w.group(0).startswith("CODTK")
                                 else w.group(0).lower(), masked)
                    again = self._google_translate_resilient(low).strip()
                    again = again[:1].upper() + again[1:]
            second = self._rebuild_api_part(again, tok_map2, p_info, use_deepl)
        except Exception as e:  # noqa: BLE001 - a primeira tentativa continua valendo
            logging.error(f"Nova tentativa de tradução falhou ({e}); mantida a primeira: {first!r}")
            return first
        good = (self._same_game_codes(src_body, second, ignore_colors=bool(p_info[4]))
                and not self._name_lost(tok_map2, second) and not self._came_untranslated(src_body, second))
        return second if good else first

    def _translate_between_codes(self, src_body, use_deepl, kind):
        """Último recurso quando a IA insiste em perder códigos: só os trechos de texto entre eles são traduzidos
        e os códigos ficam exatamente onde estão no inglês."""
        pieces = re.split("(" + _MASK_TOKEN_RE.pattern + ")", src_body)
        pieces = [p for p in pieces if p is not None]
        todo = [i for i, p in enumerate(pieces) if not _MASK_TOKEN_RE.fullmatch(p) and re.search(r"[A-Za-z]{2}", p)]
        if not todo:
            return src_body
        cores = [pieces[i].strip() for i in todo]
        if use_deepl:
            # (o texto vai como XML: "Breach & Clear" e "<nome>" precisam do escape)
            got = self._translate_via_deepl_api([html.escape(c, quote=False) for c in cores],
                                                context=self._build_deepl_context([src_body], None, kind=kind))
        else:
            got = [self._google_translate_resilient(c).strip() for c in cores]
        for i, core, pt in zip(todo, cores, got):
            if core[:1].islower() and pt[:1].isupper():
                pt = pt[:1].lower() + pt[1:]
            if not re.search(r"[.!?]$", core):
                pt = pt.rstrip(".")
            pieces[i] = pieces[i].replace(core, html.unescape(pt), 1)
        return self._post_clean_text("".join(pieces))

    _NAME_SUFFIX_RE = re.compile(r"(!?\s*\+\s*\$?&&\d+|!?\s*\(\+\d+\):?)\s*$")

    def _known_name_translation(self, en_text, ref_id):
        """Tradução pronta quando o texto inteiro é um nome conhecido (vantagem, série de abates, prêmio),
        com ou sem bônus no fim: "Triple Kill +&&1" -> "Abate Triplo +&&1". Só nas chaves de NAME_KEY_PREFIXES."""
        if not ref_id or not ref_id.startswith(NAME_KEY_PREFIXES) or "DESC" in ref_id:
            return None
        lead = en_text[:len(en_text) - len(en_text.lstrip())]
        trail = en_text[len(en_text.rstrip()):]
        core = en_text.strip()
        m = self._NAME_SUFFIX_RE.search(core)
        suffix = ""
        if m:
            core, suffix = core[:m.start()].rstrip(), core[m.start():]
            # "(+2000):" -> "(+2.000):"
            suffix = re.sub(r"(?<=\(\+)\d{4,}", lambda n: f"{int(n.group(0)):,}".replace(",", "."), suffix)
        pt = GAME_NAME_TRANSLATIONS.get(core)
        if pt is None:
            return None
        return self._post_clean_text(lead + pt + suffix + trail)

    # ------------------------------------------------------------- tradução
    def translate_batch_chunk_preserving_tokens(self, en_texts_list, context_lines=None, ref_ids=None, kind=None):
        """Traduz uma lista de textos do jogo preservando códigos (^3, [{+activate}], &&1...).

        context_lines: falas vizinhas da mesma cena (inglês), usadas como contexto no DeepL.
        ref_ids: chaves das linhas (MENU_..., SUBTITLE_...): escolhem o contexto certo (interface ou falas).
        kind: força o tipo de texto ('dialogue', 'ui', 'game'); as legendas dos vídeos usam 'dialogue'."""
        # Ícones de botão do Xbox 360: trocados por códigos seguros aqui (caminho único do DeepL e do Google)
        leads, bodies = [], []
        for text in en_texts_list:
            safe = _icons_to_private(text)
            m = _LEAD_ICON_RE.match(safe) or _LEAD_BUTTON_RE.match(safe)
            leads.append(m.group(1) if m else "")
            bodies.append(safe[m.end():] if m else safe)
        out = self._translate_chunk_without_icons(bodies, context_lines, ref_ids, kind)
        refs = list(ref_ids) if ref_ids and len(ref_ids) == len(bodies) else [None] * len(bodies)
        # (tradução revisada por chave já vem com o texto inteiro: não ganha o ícone de novo)
        return [_icons_from_private(t if r in GAME_REVIEWED_KEY_TRANSLATIONS else lead + (t or ""))
                for lead, t, r in zip(leads, out, refs)]

    @staticmethod
    def _known_sentence(sentence, spoken, use_deepl):
        """Tradução pronta de uma frase inteira, ou None. As falas de rádio só valem em legendas."""
        key = re.sub(r"\s+", " ", sentence.strip()).lower()
        pt = EXACT_MILITARY_UTTERANCES.get(key)
        if pt is None and spoken:
            pt = RADIO_LINES.get(key) or (None if use_deepl else GOOGLE_LINES.get(key))
        return pt

    def _plan_api_piece(self, part, speaker_prefix, breaks, use_deepl, plans, segments, token_maps, dashed):
        """Prepara um pedaço de texto para a IA (mascara códigos e nomes) e o anota em 'plans'. O que só tem códigos
        e nomes sai pronto."""
        lead_ws = part[:len(part) - len(part.lstrip())]
        trail_ws = part[len(part.rstrip()):]
        word_color, clean_body = self._detect_word_by_word_color(part.strip())
        # \\" do .str vira aspa de verdade para a IA entender a citação; o escape volta no fim
        escaped_double = '\\"' in clean_body
        clean_body = clean_body.replace('\\"', '"')
        masked, tok_map = self._mask_segment(clean_body, use_xml_tags=use_deepl)
        visible = re.sub(r'<x id="\d+">.*?</x>|CODTK\d+X', '', masked)
        if not re.search(r'[A-Za-zÀ-ÿ]', visible):
            body_pt = part.strip()
            if any(t.get("glossary_pt") for t in tok_map) and not word_color:
                body_pt = self._unmask_segment(masked, tok_map)  # a linha inteira é um nome ("Hunter Two-One.")
                if escaped_double:
                    body_pt = body_pt.replace('"', '\\"')
            plans.append(("const", f"{lead_ws}{speaker_prefix}{body_pt}{trail_ws}"))
            return
        if use_deepl:
            masked, dash_added = self._deepl_safe_possessive(masked)
            if dash_added:
                dashed.add(len(segments))
        plans.append(("api", len(segments), lead_ws, speaker_prefix, word_color, trail_ws, breaks, clean_body,
                      escaped_double))
        segments.append(masked)
        token_maps.append(tok_map)

    def _translate_chunk_without_icons(self, en_texts_list, context_lines=None, ref_ids=None, kind=None):
        """Miolo da tradução em lote; os ícones do Xbox 360 já chegam como U+E0XX."""
        use_deepl = self._is_deepl_selected()
        if kind is None:
            kind = self._text_kind(en_texts_list, ref_ids)
        line_plans = []
        segments_to_translate = []
        segment_token_maps = []
        dashed_segments = set()  # pedaços que foram ao DeepL com "- " na frente (ver _deepl_safe_possessive)

        refs = list(ref_ids) if ref_ids and len(ref_ids) == len(en_texts_list) else [None] * len(en_texts_list)
        for en_text, ref in zip(en_texts_list, refs):
            if not en_text or not en_text.strip():
                line_plans.append(("raw", en_text))
                continue
            if ref and ref in GAME_REVIEWED_KEY_TRANSLATIONS:
                # Tradução revisada por chave (mw2_dicionario.GAME_REVIEWED_KEY_TRANSLATIONS): sai pronta, sem gastar
                # a IA. NÃO usa o DEEP_KEY_OVERRIDES: no MW2 ele tem 371 textos herdados do MW3.
                line_plans.append(("raw", self._normalize_dashes(GAME_REVIEWED_KEY_TRANSLATIONS[ref])))
                continue
            known_name = self._known_name_translation(en_text, ref)
            if known_name is not None:
                # Nome de vantagem/série/prêmio (mw2_dicionario.GAME_NAME_TRANSLATIONS): o DeepL deixava em inglês
                line_plans.append(("raw", known_name))
                continue

            ready = ready_translation(en_text, ref)
            if ready is not None:
                # Patente, arma, tecla, missão ou nome nos créditos (mw2_correcoes): sai sem gastar a IA
                line_plans.append(("raw", self._normalize_dashes(ready)))
                continue

            spoken = kind == "dialogue"
            part_plans = []
            for part, breaks in self._group_line_parts(en_text):
                if not part.strip():
                    part_plans.append(("empty", part))
                    continue

                lead_ws = part[:len(part) - len(part.lstrip())]
                trail_ws = part[len(part.rstrip()):]
                core = part.strip()

                speaker_prefix, body = self._extract_speaker_prefix(core)
                speaker_prefix = translate_speaker(speaker_prefix)
                if not body.strip():
                    part_plans.append(("const", lead_ws + speaker_prefix + body + trail_ws))
                    continue

                norm_body = re.sub(r'\s+', ' ', body.strip()).lower()
                exact_pt = self._known_sentence(norm_body, spoken, use_deepl) if breaks == 0 else None
                if exact_pt:
                    part_plans.append(("const", f"{lead_ws}{speaker_prefix}{exact_pt}{trail_ws}"))
                    continue

                if breaks == 0:
                    # Frase a frase: "Move!  Now!" (todas conhecidas) sai pronto, com o espaçamento original
                    pieces = re.split(r"(?<=[.!?])(\s+)", body.strip())
                    sentences = pieces[0::2]
                    known = [self._known_sentence(s, spoken, use_deepl) for s in sentences]
                    if len(sentences) > 1 and all(known):
                        pieces[0::2] = known
                        part_plans.append(("const", f"{lead_ws}{speaker_prefix}{''.join(pieces)}{trail_ws}"))
                        continue
                    if not use_deepl and any(known):
                        # No Google, as conhecidas saem prontas e só o resto vai para ele, em pedaços separados
                        group, run = [("const", lead_ws + speaker_prefix)], ""
                        for i, piece in enumerate(pieces):
                            is_known = i % 2 == 0 and known[i // 2]
                            if not is_known:
                                run += piece
                                continue
                            if run.strip():
                                self._plan_api_piece(run, "", 0, use_deepl, group, segments_to_translate,
                                                     segment_token_maps, dashed_segments)
                            elif run:
                                group.append(("const", run))
                            run = ""
                            group.append(("const", known[i // 2]))
                        if run:
                            self._plan_api_piece(run, "", 0, use_deepl, group, segments_to_translate,
                                                 segment_token_maps, dashed_segments)
                        group.append(("const", trail_ws))
                        part_plans.append(("group", group))
                        continue

                self._plan_api_piece(lead_ws + body + trail_ws, speaker_prefix, breaks, use_deepl, part_plans,
                                     segments_to_translate, segment_token_maps, dashed_segments)

            line_plans.append(("parts", part_plans))

        translated_segments = []
        if segments_to_translate:
            if use_deepl:
                ctx = self._build_deepl_context(en_texts_list, context_lines, kind=kind)
                # Pedaço repetido no lote vai uma vez só (a cota é por caractere)
                unique = list(dict.fromkeys(segments_to_translate))
                got = self._translate_via_deepl_api(unique, context=ctx)
                translated_segments = ([dict(zip(unique, got))[t] for t in segments_to_translate]
                                       if len(got) == len(unique) else [])
                if len(translated_segments) != len(segments_to_translate):
                    raise RuntimeError("O DeepL devolveu uma quantidade de linhas diferente da enviada.")
                translated_segments = self._fix_deepl_truncated(segments_to_translate, translated_segments, ctx)
                for i in dashed_segments:
                    translated_segments[i] = re.sub(r"^\s*-\s*", "", translated_segments[i])
            else:
                joined_payload = "\n".join(segments_to_translate)
                translated_block = self._google_translate_resilient(joined_payload)
                split_lines = [ln.strip() for ln in translated_block.split("\n")]
                if len(split_lines) != len(segments_to_translate):
                    # Linha em branco a mais na resposta (nenhum pedaço enviado é vazio): não precisa refazer
                    # o lote inteiro linha por linha (10x mais chamadas e mais chance de bloqueio do Google)
                    split_lines = [ln for ln in split_lines if ln]
                if len(split_lines) == len(segments_to_translate):
                    translated_segments = split_lines
                else:
                    for seg in segments_to_translate:
                        translated_segments.append(self._google_translate_resilient(seg))
                        time.sleep(0.3)

        def _rebuild(p_info):
            ptype = p_info[0]
            if ptype in ("empty", "const"):
                return p_info[1]
            if ptype == "group":
                return "".join(_rebuild(p) for p in p_info[1])
            seg_idx, speaker_prefix, word_color, src_body = p_info[1], p_info[3], p_info[4], p_info[7]
            tok_map = segment_token_maps[seg_idx]
            unmasked = self._rebuild_api_part(translated_segments[seg_idx], tok_map, p_info, use_deepl)
            # (texto com cor palavra a palavra: a cor é recolocada em toda palavra, então só os outros códigos
            # são conferidos)
            if not self._same_game_codes(src_body, unmasked, ignore_colors=bool(word_color)):
                # A IA perdeu (ou duplicou) um código do jogo: traduz este pedaço de novo, sozinho
                unmasked = self._retry_lost_codes(segments_to_translate[seg_idx], tok_map, p_info, use_deepl,
                                                  unmasked, en_texts_list, context_lines, kind)
            elif self._name_lost(tok_map, unmasked) or self._came_untranslated(src_body, unmasked):
                unmasked = self._retry_bad_answer(tok_map, p_info, use_deepl, unmasked)
            return f"{p_info[2]}{speaker_prefix}{unmasked}{p_info[5]}"

        final_results = []
        for plan, src_en in zip(line_plans, en_texts_list):
            if plan[0] == "raw":
                final_results.append(plan[1])
                continue
            joined_line = fix_by_source(src_en, r"\n".join(_rebuild(p) for p in plan[1]), kind)
            final_results.append(self._post_clean_text(joined_line, apply_overrides=False))

        return final_results
