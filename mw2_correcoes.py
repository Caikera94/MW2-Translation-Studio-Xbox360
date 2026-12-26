# -*- coding: utf-8 -*-
"""Regras do MW2 para a tradução automática (DeepL e Google).

  • textos prontos, sem gastar a IA: patentes, armas com acessórios, teclas, missões, nomes nos créditos;
  • nomes de quem fala e indicativos de rádio ("Hunter Two-One" -> "Hunter 2-1");
  • gíria de rádio trocada por inglês simples antes do Google;
  • acertos que só valem quando o INGLÊS da linha tem a palavra ("aula" só vira "classe" se ele diz "class").

Os termos seguem a tradução do MW2 já usada no projeto (contagem feita nas 6.224 frases em 23/12/2026) e as regras
saíram da medição real nos dois motores no mesmo dia. Parte veio do mw3_correcoes.py do MW3 Studio.
"""
import re

_L = "A-Za-zÀ-ÿ"

# =============================================================================
# PORTUGUÊS DE PORTUGAL -> BRASIL (valem sempre)
# =============================================================================
_GERUND = {"a": "ando", "e": "endo", "i": "indo"}
LUSO_TO_BR = [
    (re.compile(rf"\b(est(?:á|ão|ou|amos|ava|avam|ávamos|ive|iver|iverem)|[Ee]stá|[Ee]stão|[Ee]stou|[Ee]stamos) a "
                rf"([{_L}]+)([aei])r\b(?!-)", re.UNICODE), lambda m: f"{m.group(1)} {m.group(2)}{_GERUND[m.group(3)]}"),
]
for _pt, _br in [
    ("contacto", "contato"), ("contactos", "contatos"), ("contactar", "contatar"), ("contacte", "contate"),
    ("telemóvel", "celular"), ("telemóveis", "celulares"), ("electrónico", "eletrônico"),
    ("electrónica", "eletrônica"), ("electrónicos", "eletrônicos"), ("electrónicas", "eletrônicas"),
    ("eletrónico", "eletrônico"), ("eletrónica", "eletrônica"), ("eletrónicos", "eletrônicos"),
    ("eletrónicas", "eletrônicas"), ("eléctrico", "elétrico"), ("eléctrica", "elétrica"), ("ecrã", "tela"),
    ("ecrãs", "telas"), ("ficheiro", "arquivo"), ("ficheiros", "arquivos"), ("utilizador", "usuário"),
    ("utilizadores", "usuários"), ("acção", "ação"), ("acções", "ações"), ("direcção", "direção"),
    ("protecção", "proteção"), ("detecção", "detecção"), ("objectivo", "objetivo"), ("objectivos", "objetivos"),
    ("projéctil", "projétil"), ("projécteis", "projéteis"), ("óptimo", "ótimo"), ("óptima", "ótima"),
    ("activar", "ativar"), ("activado", "ativado"), ("activada", "ativada"), ("activo", "ativo"), ("activa", "ativa"),
    ("desactivar", "desativar"), ("desactivado", "desativado"), ("desactivada", "desativada"),
    ("seleccionar", "selecionar"), ("seleccione", "selecione"), ("seleccionado", "selecionado"), ("actual", "atual"),
    ("actualizar", "atualizar"), ("actualização", "atualização"), ("actividade", "atividade"), ("planear", "planejar"),
    ("planeado", "planejado"), ("registo", "registro"), ("registos", "registros"), ("controlo", "controle"),
    ("controlos", "controles"), ("autocarro", "ônibus"), ("autocarros", "ônibus"), ("génio", "gênio"),
    ("tónico", "tônico"), ("quilómetro", "quilômetro"), ("quilómetros", "quilômetros"), ("helos", "helicópteros"), ("aliviámos", "aliviamos"), ("chegámos", "chegamos"), ("perdemo-los", "perdemos eles"),
]:
    if _pt != _br:
        LUSO_TO_BR.append((re.compile(rf"(?<![{_L}-]){_pt}(?![{_L}-])", re.IGNORECASE),
                           lambda m, br=_br: _match_case(m.group(0), br)))


def _match_case(model, word):
    if len(model) > 1 and model.isupper():
        return word.upper()
    return word[0].upper() + word[1:] if model[:1].isupper() else word

# =============================================================================
# INDICATIVOS DE RÁDIO E NOMES PRÓPRIOS COM TRADUÇÃO FIXA
# =============================================================================
_DIGITS = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
           "eight": "8", "nine": "9"}
_NUM = r"(?:[Zz]ero|[Oo]ne|[Tt]wo|[Tt]hree|[Ff]our|[Ff]ive|[Ss]ix|[Ss]even|[Ee]ight|[Nn]ine|\d{1,2})"
CALLSIGN_RE = re.compile(
    r"(?<![A-Za-z0-9_'-])(?:"
    r"(?:Hunter|Dagger|Disciple|Butcher|Hornet|Warhorse|WarHorse|Badger|Kilo|Kestrel|Avatar|Goliath|Raptor|Viper|Bravo|Alpha|"
    r"Gunslinger|Ranger|Zulu X-Ray|Sierra|Echo|Overlord|Metal|Rhino)[ -]" + _NUM + r"(?:-" + _NUM + r")?(?:[ -]Actual)?"
    r"|[OTFSENZ][a-z]+-" + _NUM + r"(?:[ -]Actual)?"          # "Dagger Two-two and Two-three"
    r"|" + _NUM + r"-(?:[Aa]lpha|[Bb]ravo|[Cc]harlie|[Dd]elta|[Ee]cho|[Ii]ndia)"   # "section five-bravo"
    r"|" + _NUM + "-" + _NUM + "-" + _NUM +                                       # "Prisoner Six-Two-Seven"
    r"|Hunter|Dagger|Disciple|Butcher|Hornet|Warhorse|Badger|Kestrel|Goliath|Oxide|Frontrunner|Gunslinger|Stryker|Thumper"
    r"|Sierra Delta|Sand Bravo|Papa Bravo|Papa Quebec|Echo Charlie|Hotel Bravo|Whiskey Hotel|Zulu X-Ray"
    r")(?![A-Za-z0-9_-])")


def callsign_pt(raw):
    """"Hunter Two-One" -> "Hunter 2-1"; "Hunter Two-One Actual" -> "Comandante Hunter 2-1"; None se não é indicativo."""
    first = re.match(r"[A-Za-z]+", raw)
    if re.match(r"[A-Z][a-z]+-", raw) and first.group(0).lower() not in _DIGITS and " " not in raw \
            and first.group(0) not in ("Hunter", "Dagger", "Hornet", "Kilo", "Gunslinger"):
        return None
    if re.fullmatch(_NUM + "-" + _NUM + "-" + _NUM, raw):
        return "".join(_DIGITS.get(n.lower(), n) for n in raw.split("-"))
    if re.fullmatch(_NUM + "-[A-Za-z]+", raw) and raw.split("-")[1].lower() not in _DIGITS:
        num, word = raw.split("-")
        return f"{_DIGITS.get(num.lower(), num)}-{'Índia' if word.lower() == 'india' else word.capitalize()}"
    actual = re.search(r"[ -]Actual$", raw)
    out = re.sub(r"(?<![A-Za-z])" + _NUM + r"(?![A-Za-z])", lambda n: _DIGITS.get(n.group(0).lower(), n.group(0)),
                 raw[:actual.start()] if actual else raw)
    return f"Comandante {out}" if actual else out


# Vão protegidos e voltam já em português, nos dois motores
FIXED_NAMES = [(re.compile(r"(?<![A-Za-z0-9_'-])(?:" + a + r")(?![A-Za-z0-9_-])"), b) for a, b in [
    (r"Shadow Company", "Companhia Shadow"),
    (r"Task Force 141", "Força-Tarefa 141"),
    (r"Gold Eagle", "Águia Dourada"),
    (r"DSM", "MAD"), (r"HVI", "VIP"),
    (r"75th Ranger Regiment", "75º Regimento Ranger"),
    (r"Predator [Dd]rone", "VANT Predator"),
    (r"Predator [Dd]rones", "VANTs Predator"),
]]

# Marcas e nomes que ficam em inglês também em CAIXA ALTA
BRAND_NAMES = ["Call of Duty", "Modern Warfare 2", "Modern Warfare", "Infinity Ward", "Activision", "Neversoft",
               "PlayStation®Network", "PlayStation®", "PlayStation", "Xbox LIVE", "Xbox Live", "DirectX", "Nvidia",
               "TrueSkill", "HDD", "XMB", "NAVY SEALS", "Navy SEALs", "Memory Stick", "Cross Media Bar", "Ranger", "Rangers"]

# =============================================================================
# QUEM FALA ("^2Captain Price: ^7..."): igual à tradução atual do projeto
# =============================================================================
SPEAKER_NAMES = {
    "AC-130 FCO": "Oficial de Controle de Fogo AC-130", "AC-130 Gunner": "Artilheiro AC-130",
    "AC-130 Pilot": "Piloto AC-130", "AC-130 TV Operator": "Operador de TV AC-130",
    "AC-130 Navigator": "Navegador AC-130", "Air Traffic Controller": "Controlador de tráfego aéreo",
    "Artillery Battery": "Bateria de Artilharia", "Captain MacTavish": "Capitão MacTavish",
    "Captain Price": "Capitão Price", "Colonel Marshall": "Coronel Marshall", "Cpl. Dunn": "Cb. Dunn",
    "Crew Chief": "Chefe de Tripulação", "Dagger Two-One": "Dagger 2-1", "Disciple Six": "Disciple 6",
    "Evac Site": "Local de evacuação", "Gunslinger-One": "Pistoleiro-1", "Helicopter Pilot": "Piloto de helicóptero",
    "Hornet Two-One": "Hornet 2-1", "Houston Command": "Comando Houston", "ISS Control": "Controle da ISS",
    "Little Bird Pilot": "Piloto do helicóptero Esquilo", "NORAD HQ": "QG NORAD", "Nome AFB": "BFA Nome",
    "Overlord (HQ Radio)": "Overlord (Rádio do QG)", "PFC Allen": "Sold. Primeira Classe Allen",
    "Pave Low Pilot": "Piloto do helicóptero", "Pvt. Wade": "Sd. Wade", "Pvt. Walden": "Sd. Walden",
    "Pvt. Wells": "Sd. Wells", "SEAL Team Leader": "Líder de Equipe SEAL", "SecDef": "Secretário de Defesa",
    "Shadow Company": "Companhia Shadow", "Shadow Company HQ": "QG da Companhia Shadow",
    "Stryker Gunner": "Artilheiro Stryker", "Sub Commander": "Comandante do Submarino",
    "TF-141 Soldier": "Soldado TF-141", "UAV Operator": "Operador de VANT", "Vandenberg AFB": "BFA Vandenberg",
    "U.S. Soldiers": "Soldados americanos",
}
_SPEAKER_LABEL_RE = re.compile(r"^(\^\d)([^:^\n]{1,35}?)([ \t]*:.*)$", re.DOTALL)


def translate_speaker(prefix):
    """"^2Captain Price: ^7" -> "^2Capitão Price: ^7". Nomes e indicativos sem tradução ficam como estão."""
    m = _SPEAKER_LABEL_RE.match(prefix or "")
    return m.group(1) + SPEAKER_NAMES.get(m.group(2).strip(), m.group(2)) + m.group(3) if m else prefix


# Patente abreviada antes de um nome ("Cpl. Dunn")
RANK_ABBREVIATIONS = {"Lt. Col.": "Ten.-Cel.", "Sgt.": "Sgt.", "Cpl.": "Cb.", "Pvt.": "Sd.", "Capt.": "Cap.",
                      "Cpt.": "Cap.", "Lt.": "Ten.", "Col.": "Cel.", "Maj.": "Maj.", "Gen.": "Gen."}
RANK_ABBREV_RE = re.compile(r"(?<![A-Za-z.])(" + "|".join(
    re.escape(k) for k in sorted(RANK_ABBREVIATIONS, key=len, reverse=True)) + r")(?= +[A-Z])")

# =============================================================================
# TEXTOS PRONTOS (sem contexto nenhum, a IA errava: "Private" -> "Privado", "Mar" -> "março")
# =============================================================================
RANK_NAMES = {
    "Recruit": "Recruta", "Private": "Soldado", "Private First Class": "Soldado de Primeira Classe",
    "Specialist": "Especialista", "Corporal": "Cabo", "Lance Corporal": "Cabo de Lança", "Sergeant": "Terceiro-sargento",
    "Staff Sergeant": "Sargento-ajudante", "Sergeant First Class": "Sargento de Primeira Classe",
    "Gunnery Sergeant": "Sargento Artilheiro", "Master Sergeant": "Segundo-sargento",
    "First Sergeant": "Primeiro-sargento", "Sergeant Major": "Sargento de Artilharia",
    "Command Sergeant Major": "Sargento-mestre", "Master Gunnery Sergeant": "Sargento-mestre de Artilharia",
    "2nd Lieutenant": "Segundo-tenente", "1st Lieutenant": "Primeiro-tenente", "Captain": "Capitão", "Major": "Major",
    "Lieutenant Colonel": "Tenente-coronel", "Colonel": "Coronel", "Brigadier General": "General de Brigada",
    "Major General": "Major-general", "Lieutenant General": "Tenente-general", "General": "General",
    "Commander": "Comandante",
}
RANK_SHORT = {
    "Rec.": "Rec.", "Pvt.": "Sd.", "PFC.": "Sd. 1ª Cl.", "Spc.": "Esp.", "Cpl.": "Cb.", "LCpl.": "Cb. L.", "Sgt.": "3º Sgt.",
    "SSgt.": "Sgt.-Aj.", "SFC.": "Sgt. 1ª Cl.", "GySgt.": "Sgt. Artilh.", "MSgt.": "2º Sgt.", "1stSgt.": "1º Sgt.",
    "SgtMaj.": "Sgt. Art.", "CSM.": "Sgt.-Me.", "MGySgt.": "Sgt.-Me. Art.", "2ndLt.": "2º Ten.", "1stLt.": "1º Ten.",
    "Capt.": "Cap.", "Maj.": "Maj.", "LtCol.": "Ten.-Cel.", "Col.": "Cel.", "BGen.": "Gen. Bda.", "MajGen.": "Maj.-Gen.",
    "LtGen.": "Ten.-Gen.", "Gen.": "Gen.", "Comm.": "Cmte.",
}
_KEYS = {
    "Unbound": "Livre", "Space": "Espaço", "Up Arrow": "Seta p/ cima", "Down Arrow": "Seta p/ baixo",
    "Left Arrow": "Seta p/ esq.", "Right Arrow": "Seta p/ dir.", "Left Mouse": "Mouse esq.",
    "Right Mouse": "Mouse dir.", "Middle Mouse": "Meio do mouse", "Wheel Up": "Roda p/ cima",
    "Wheel Down": "Roda p/ baixo", "Pause": "Pausa", "Semicolon": "Ponto e vírgula", "or": "ou", "use": "usar",
}
_MONTHS = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
                   "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()))
_MISSIONS = {
    "O Cristo Redentor": "O Cristo Redentor", "Sniper Fi": "Sniper Fi", "Race": "Corrida", "The Pit": "O Poço",
    "Overwatch": "Vigilância", "Evasion": "Evasão", "Big Brother": "Grande Irmão", "Bomb Squad": "Esquadrão de Bombas",
    "Wreckage": "Escombros", "Body Count": "Contagem de Corpos", "Snatch & Grab": "Roubo Relâmpago", "Hidden": "Oculto",
    "Time Trial": "Contra o Relógio", "Homeland Security": "Segurança Interna", "Breach & Clear": "Invasão e Limpeza",
    "Wardriving": "Condução", "Suspension": "Suspensão", "Acceptable Losses": "Perdas Aceitáveis",
    "Estate Takedown": "Tomada de Propriedade", "Wetwork": "Trabalho de Campo", "Armor Piercing": "Perfuração de Armadura",
    "High Explosive": "Altamente Explosivo",
}
_MODES = {
    "Free-for-all": "Todos contra Todos", "Team Deathmatch": "Mata-Mata em Equipe", "Deathmatch": "Mata-Mata",
    "Search and Destroy": "Localizar e Destruir", "Capture the Flag": "Capture a Bandeira",
    "Headquarters": "Quartel-general", "Domination": "Dominação", "Sabotage": "Sabotagem", "Demolition": "Demolição",
    "Global Thermo-Nuclear War": "Guerra Termonuclear Global",
}
_MP_MAPS = set("Highrise Karachi Skidrow Favela Quarry Wasteland Derail Underpass Estate Rundown Scrapyard Afghan "
               "Terminal Rust Invasion".split()) | {"Sub Base"}
_UI = {
    "Recruit": "Recruta", "Regular": "Regular", "Hardened": "Casca-Grossa", "Veteran": "Veterano",
    "Throttle": "Acelerar", "Steer": "Manobrar", "Southpaw": "Canhoto", "Legacy Southpaw": "Canhoto Clássico",
    "Stand": "Levantar", "Hits": "Acertos", "Misses": "Erros", "Aim Assist": "Assistência de Mira", "Sprint": "Correr", "Chase": "Seguir", "Lottery": "Loteria", "Friend List": "Lista de Amigos",
    "Leaderboards": "Placares de Líderes", "Bootcamp": "Treinamento", "Perks": "Vantagens", "Upgrade": "Melhoria",
    "Match Bonus": "Bônus da Partida", "Match Bonus:": "Bônus da Partida:", "Lobby": "Sala", "Party": "Grupo",
    "LAN Party": "Rede Local", "LAN Party Setup": "Configuração da Rede Local", "Host": "Host", "British": "Britânico",
    "Online": "Online", "Extras": "Extras", "Mono": "Mono", "Create a Class": "Criar uma Classe",
    "Friends": "Amigos", "System Link": "Rede Local", "Killcam": "Killcam", "Killcam:": "Killcam:", "at": "a",
    # Rótulos de botão: infinitivo ("Select" virava "Selecione", "Join" virava "Junte-se")
    "Select": "Selecionar", "Join": "Entrar", "Join Game": "Entrar no jogo", "Join Session": "Entrar na sessão",
    "Back": "Voltar", "Cancel": "Cancelar", "Refresh": "Atualizar", "Continue": "Continuar", "Done": "Concluído",
    "Create game": "Criar jogo", "Start game": "Iniciar jogo", "End game": "Encerrar jogo", "Leave game": "Sair do jogo",
    "Find game": "Encontrar jogo", "find game": "encontrar jogo", "Sign In To Profile": "Entrar no perfil",
    "Change Users": "Trocar de usuário", "Select Offline Profile": "Selecionar perfil offline",
    "Change Offline Profile": "Alterar perfil offline", "Toggle Mute": "Ativar/desativar mudo",
    "Kick Player": "Expulsar jogador", "Page up": "Página acima", "Page down": "Página abaixo", "Stance Up": "Levantar",
    "Select Save Device": "Selecionar dispositivo de armazenamento",
    "Re-Select Save Device": "Selecionar outro dispositivo de armazenamento",
    "UPDATE FAILED TO SAVE": "FALHA AO SALVAR A ATUALIZAÇÃO", "PMC Strike": "PMC Strike", "PMC Crossfire": "PMC Crossfire", "PMC Crash": "PMC Crash",
    "PMC Highrise": "PMC Highrise", "TM": "TM", "Mods:": "Mods:", "LOD:": "LOD:",
}
_ATTACH = {
    "ACOG Sight": "Mira ACOG", "ACOG": "ACOG", "Red Dot Sight": "Mira de ponto vermelho", "Red Dot": "Ponto vermelho",
    "Holographic Sight": "Mira holográfica", "Holographic": "Holográfica", "Thermal Sight": "Mira térmica",
    "Thermal": "Térmica", "Silenced": "Silenciada", "Silencer": "Silenciador", "Foregrip": "Empunhadura frontal",
    "Extended Mags": "Carregadores grandes", "FMJ": "RM", "Bling": "Joia", "Rapid Fire": "Alta cadência",
    "Heartbeat Sensor": "Sensor de pulsação", "Heartbeat": "Pulsação", "Grenade Launcher": "Lança-granadas",
    "Grenade Laucher": "Lança-granadas", "Grenadier": "Granadeira", "Akimbo": "Dupla", "Tactical Knife": "Faca tática",
    "Scoped": "Com mira", "Scope": "Mira", "Sonic Boom": "Estrondo sônico", "Shotgun": "Escopeta",
}
_ATTACH_ALT = "|".join(re.escape(a) for a in sorted(_ATTACH, key=len, reverse=True))
# (só modelo de arma: "Care Package Marker" e "Blue Tiger" não são)
_MODEL = (
    r"((?:[A-Z]{1,5}-?\d[\w.-]*|FAL|FAMAS|ACR|SCAR-H|AUG HBAR|TAR-21|RPD|SPAS-12|Striker|Ranger|Model 1887|Dragunov|"
    r"Intervention|Vector|UMP45|Mini-Uzi|PP2000|TMP|Desert Eagle|\.44 Magnum|Barrett \.50cal|USP \.45|M1911 \.45|"
    r"M249 SAW|L86 LSW|M21 EBR|M14 EBR|MG4|Javelin|Stinger|Thumper|WA2000|M93 Raffica|Winchester 1200|Beretta 393)"
    r"(?: EBR| LSW| SAW| HBAR)?)")
_MODEL_RE = re.compile("^" + _MODEL + "$")
_WEAPON_RE = re.compile("^" + _MODEL + r"((?:(?:,| &| and)? (?:w/ )?(?:" + _ATTACH_ALT + r"))+)$")
_BASES = {".44 Magnum": "Magnum 0.44", "Barrett .50cal": "Barrett calibre .50"}


def weapon_name(text):
    """"AK-47 Red Dot Sight" -> "AK-47: Mira de ponto vermelho"; "ACR w/ Shotgun" -> "ACR com escopeta"."""
    m = _WEAPON_RE.match(text)
    if not m:
        return None
    base = _BASES.get(m.group(1), m.group(1))
    tail = m.group(2).strip()
    if tail == "w/ Shotgun":
        return f"{base} com escopeta"
    out = f"{base}: "
    for i, a in enumerate(re.finditer(r"(w/ )?(" + _ATTACH_ALT + ")", tail)):
        part = _ATTACH[a.group(2)]
        out += part if i == 0 else (" com " if a.group(1) else ", ") + (
            part if part.isupper() else part[0].lower() + part[1:])
    return out


# Créditos: só vai para a IA a linha que tem palavra de cargo ("CLIFF HOOPER" virava "HOOPER DO PENHASCO")
_CREDIT_WORDS_RE = re.compile(
    r"\b(?:additional|support|team|testers?|testing|design(?:ed|er|ers)?|sound|composed|developed|thanks?|courtesy|"
    r"development|actors?|management|relations|locali[sz]ation|leads?|programm(?:er|ing)|assistant|managers?|associates?|"
    r"written|writing|story|step|provided|fonts|licensed|tools|producers?|produced|production|directors?|directed|direction|reception|"
    r"marketing|consultants?|advisors?|motion|operations|planning|packaging|coordinators?|published|quality|assurance|"
    r"administrat(?:or|ion|ive)|technicians?|technical|technology|copyright|supplied|trademarks?|engineers?|engineering|"
    r"artists?|art|animat(?:ion|ors?)|writers?|executive|supervisors?|specialist|analysts?|services|affairs|audio|music|"
    r"editors?|editing|recorded|recording|mixed|percussion|violin|soloists|themes|talent|cast|cinematic|movies|stunts?|"
    r"weapons|armorer|translations|satellite|interns?|babies|baby|head|chief|vp|president|public|publicist|junior|"
    r"outsourcing|lab|labs|qa|human|office|scripting|characters|similarity|elements|permission|courtesy|label|menu|"
    r"requirements|customer|today|and the|the development|does not|please visit|men and women|concept|video)\b",
    re.IGNORECASE)
_CREDIT_KEEP = {"SHADOWS IN DARKNESS", "SPOV", "VYKARIAN", "EARBASH AUDIO, INC", "INDEPENDENT STUDIO SERVICES",
                "PCB PRODUCTIONS, ENCINO, CA", "SIDE-UK, LONDON, UK", "TODD SUE"}
_CREDITS = {
    "LEAD": "LÍDER", "LEADS": "LÍDERES", "PROJECT LEAD": "LÍDER DE PROJETO", "ENGINEERING LEADS": "LÍDERES DE ENGENHARIA",
    "DESIGN LEADS": "LÍDERES DE DESIGN", "ART LEADS": "LÍDERES DE ARTE", "ANIMATION LEADS": "LÍDERES DE ANIMAÇÃO",
    "AUDIO LEAD": "LÍDER DE ÁUDIO", "ENGINEERING": "ENGENHARIA", "ART": "ARTE", "ANIMATION": "ANIMAÇÃO", "AUDIO": "ÁUDIO",
    "INTERNS": "ESTAGIÁRIOS", "ARMORER": "ARMEIRO", "TRANSLATIONS": "TRADUÇÕES", "TODAY.": "HOJE MESMO.",
    "SPECIAL THANKS": "AGRADECIMENTOS ESPECIAIS", "STEP 3": "ETAPA 3", "PRODUCTION BABIES": "BEBÊS DA PRODUÇÃO",
    "SPOV PRODUCTION BABIES": "BEBÊS DA PRODUÇÃO DA SPOV", "VOICE TALENT": "ELENCO DE VOZ",
    "ADDITIONAL VOICE TALENT": "ELENCO DE VOZ ADICIONAL", "PUBLIC RELATIONS": "RELAÇÕES PÚBLICAS",
    "QUALITY ASSURANCE": "CONTROLE DE QUALIDADE", "QA TESTERS": "TESTADORES DE QA", "STORY BY": "HISTÓRIA DE",
    "PLEASE VISIT NAVY.COM/SEALS OR CALL 1.888.USN.SEAL TO SPEAK WITH A SEAL":
        "ACESSE NAVY.COM/SEALS OU LIGUE PARA 1.888.USN.SEAL PARA FALAR COM UM SEAL",
    "WRITTEN BY": "ESCRITO POR", "CAST (in order of appearance)": "ELENCO (por ordem de aparição)",
}
_BABY_RE = re.compile(r"^baby (.+) and mother (.+)$")


def credit_line(core):
    """Créditos: cargo pronto, o próprio nome quando é uma pessoa/empresa, ou None (cargo que vai para a IA)."""
    if core in _CREDITS:
        return _CREDITS[core]
    m = _BABY_RE.match(core)
    if m:
        return f"bebê {m.group(1)} e mãe {m.group(2)}"
    if core in _CREDIT_KEEP or not _CREDIT_WORDS_RE.search(core):
        return core
    return None


def _lookup(table, text):
    """Procura no dicionário; em CAIXA ALTA a tradução também sai em caixa alta."""
    if text in table:
        return table[text]
    if text.isupper() and len(text) > 3:
        pt = next((v for k, v in table.items() if k.upper() == text), None)
        return pt.upper() if pt else None
    return None


def ready_translation(en_text, ref_id):
    """Tradução pronta de um texto de interface pela chave dele, ou None. Os espaços das pontas são mantidos."""
    core = (en_text or "").strip()
    if not ref_id or not core or ref_id.startswith(("SUBTITLE_", "VIDSUBTITLES_")):
        return None
    pt = None
    if ref_id.startswith("CREDIT_"):
        pt = credit_line(core)
    elif ref_id.startswith("RANK_"):
        m = re.match(r"^(.+?) ((?:I|V|X)+|&&\d+)$", core)
        if re.fullmatch(r"[IVX]+", core):
            pt = core  # "I" sozinho virava "eu"
        elif m and m.group(1) in RANK_NAMES:
            pt = f"{RANK_NAMES[m.group(1)]} {m.group(2)}"
        else:
            pt = RANK_NAMES.get(core) or RANK_SHORT.get(core)
    elif ref_id.startswith("WEAPON_"):
        pt = weapon_name(core)
        if pt is None and _MODEL_RE.match(core):
            pt = _BASES.get(core, core)  # só o modelo ("AUG HBAR")
    elif ref_id.startswith("KEY_"):
        m = re.fullmatch(r"(Joystick|Auxiliary|Aux) ?(\d+)", core)
        pt = f"{'Joystick' if m.group(1) == 'Joystick' else 'Auxiliar'} {m.group(2)}" if m else _KEYS.get(core)
    elif ref_id.startswith("EXE_MONTH"):
        pt = _MONTHS.get(core)
    elif ref_id.startswith("PRESENCE_"):
        pt = core if core in _MP_MAPS else _MISSIONS.get(core) or _lookup(_MODES, core)
    elif ref_id.startswith(("AC130_HUD", "PAINTER_")):
        pt = core  # siglas do visor do AC-130; ferramenta interna dos criadores do jogo
    if pt is None and ref_id.startswith(("MENU_", "PLATFORM_", "XBOXLIVE_", "RANK_", "WEAPON_", "PMC_", "ESTATE_DSM")):
        pt = _lookup(_UI, core) or _lookup(_MODES, core)
    if pt is None:
        m = re.fullmatch(r"((?:Difficulty: |Lower to |Completed ))(Recruit|Regular|Hardened|Veteran)", core)
        if m:
            pt = {"Difficulty: ": "Dificuldade: ", "Lower to ": "Diminuir para ",
                  "Completed ": "Concluído: "}[m.group(1)] + _UI[m.group(2)]
    if pt is None:
        return None
    start = en_text.index(core)
    return en_text[:start] + pt + en_text[start + len(core):]


# =============================================================================
# FALAS CURTAS
# =============================================================================
# Valem nos dois motores, só em legendas (somam-se ao EXACT_MILITARY_UTTERANCES do dicionário)
RADIO_LINES = {
    "star!": "Estrela!", "texas!": "Texas!", "oscar mike.": "A caminho.", "feet dry.": "Em terra firme.",
    "feet wet.": "Sobre a água.", "good night.": "Boa noite.", "goodnight.": "Boa noite.", "goodnight": "Boa noite",
    "tango down": "Alvo abatido", "target down.": "Alvo abatido.", "target eliminated.": "Alvo eliminado.",
    "i'm hit!": "Fui atingido!", "direct hit.": "Impacto direto.", "nice one.": "Boa.", "nice one!": "Boa!",
    "yes sir!": "Sim, senhor!", "yes, sir!": "Sim, senhor!", "yes sir.": "Sim, senhor.", "go! go!": "Vai! Vai!",
    "let's go! let's go!": "Vamos! Vamos!", "impressive.": "Impressionante.", "one!": "Um!", "two!": "Dois!",
    "three!": "Três!", "back up!": "Para trás!", "back up! back up!": "Para trás! Para trás!",
    "back up back up!": "Para trás, para trás!", "copy that": "Entendido", "standby": "Aguarde", "hooah!": "Hooah!", "hooah.": "Hooah.",
}
# Só no Google, que não vê o contexto (o DeepL recebe a cena e acerta sozinho)
GOOGLE_LINES = {
    "move!": "Mexam-se!", "move.": "Ande.", "hide!": "Esconda-se!", "shot!": "Tiro!", "tracking!": "Rastreando!",
    "incoming!": "Inimigos a caminho!", "look out!": "Cuidado!", "drive!": "Acelera!", "run!": "Corra!", "cover me!": "Me dê cobertura!",
    "cover me.": "Me dê cobertura.", "push through!": "Avancem!", "push push push!": "Avancem, avancem!",
    "steady!": "Firme!", "steady.": "Firme.", "mount up!": "Todos aos veículos!", "go loud!": "Ataquem!", "open fire!": "Abram fogo!", "hit it.": "Vai.", "move out!": "Avancem!",
    "move out.": "Avancem.", "eyes up!": "Fiquem atentos!", "hang tight!": "Aguente firme!", "hold up.": "Espere.",
    "that's a hit.": "Esse acertou.", "secondaries.": "Explosões secundárias.", "your call.": "Você decide.",
    "street clear!": "Rua limpa!", "got a visual!": "Contato visual!", "behind us!": "Atrás de nós!",
}

# =============================================================================
# INGLÊS MAIS SIMPLES ANTES DO GOOGLE
# =============================================================================


def _keep(low):
    """Troca que mantém a maiúscula do começo."""
    return lambda m: low[0].upper() + low[1:] if m.group(0)[0].isupper() else low


GOOGLE_PLAIN_ENGLISH = [(re.compile(a), b) for a, b in [
    (r"(?<![A-Za-z])'?em\b", "them"),
    (r"\b[Ll]ight (?:them|him) up\b", _keep("open fire on them")),
    (r"\b[Tt]ake out (?=(?:the|that|this|those|these|all|any|their|his|its|every|enemy)\b)", _keep("eliminate ")),
    (r"\b[Tt]ake (?:them|em) out\b", _keep("eliminate them")),
    (r"\b[Tt]ake it out\b", _keep("destroy it")),
    (r"\b[Mm]ovin[g'] out\b", _keep("leaving")), (r"(?<=[a-z,] )Private(?=[.!?])", "soldier"),
    (r"\b[Ff]ast[ -]movers\b", _keep("fighter jets")), (r"\byour victors\b", "your vehicles"),
    (r"\bgetting close to bingo fuel\b", "almost out of fuel"), (r"\brunning on fumes\b", "almost out of fuel"),
    (r"\b([A-Z][a-z]+) is down\b(?=[!,.]|, I repeat)", r"\1 was shot down"), (r"\bPartner down\b", "Partner was shot down"),
    (r"\bto go prone\b", "to lie down"), (r"\bto cook off live grenades\b", "to hold the grenade before throwing it"),
    (r", out([.!])\s*$", r", desligo\1"),
    (r"\b[Tt]ake him out\b", _keep("eliminate him")),
    (r"(?<!like a )(?<!of a )(?<!Little )\bbirds\b", "helicopters"),
    (r"(?<!like a )\bbird\b", "helicopter"),
    (r"\b[Hh]elos?\b", lambda m: ("H" if m.group(0)[0] == "H" else "h") + "elicopter" + ("s" if m.group(0)[-1] == "s" else "")),
    (r"\benemy armor\b", "enemy armored vehicles"), (r"(?:(?<=[.!?] )|^)Engaging\b", "We are attacking"), (r"\b[Ee]ngaging\b", _keep("attacking")),
    (r"\bwe have a lock\b", "we have the target in our sights"), (r"(?<=[a-z\d]) copies,", ", understood,"),
    (r"\b[Ll]aze\b", _keep("mark")), (r"\b[Pp]aint (?=(?:the )?targets?\b)", _keep("mark ")),
    (r"\bKIAs\b", "enemies killed"), (r"\bKIA\b", "destroyed"),
    (r"\b(sitrep|status|corner|position) over(?=[.?!]\s*$)", r"\1, câmbio"), (r"\b[Ss]itrep\b", _keep("status report")),
    (r"\b[Tt]angos\b", _keep("targets")), (r"\b[Tt]ango\b(?! (?:[A-Z]|\d))", _keep("target")),
    (r"\b[Bb]ogeys\b", _keep("enemies")), (r"\b[Bb]ogey\b", _keep("enemy")),
    (r"\b(?:enemy )?foot-mobiles\b", "enemies on foot"),
    (r"\b[Cc]ontacts?(?=,? (?:to the )?(?:north|south|east|west|left|right|dead ahead|\d+ o'clock|front|above|behind))",
     _keep("enemies")),
    (r"\b(?:our|your|my) six\b", "the rear"),
    (r"\b[Ff]ire ?teams\b", _keep("attack teams")),
    (r"\b[Ff]ire ?team\b", _keep("attack team")),
    (r"\b[Ff]rags\b", _keep("frag grenades")),
    (r"\b[Ff]lash ?bangs?\b", _keep("flash grenade")),
    (r"\b[Ss]ide ?arm\b", _keep("secondary weapon")),
    (r"\b(un)?suppressed weapon\b", lambda m: ("weapon without a silencer" if m.group(1) else "silenced weapon")),
    (r"\b[Ww]e're [Oo]scar [Mm]ike\b", _keep("we're on our way")),
    (r"\b[Ww]e are [Oo]scar [Mm]ike\b", _keep("we're on our way")),
    (r"\b[Oo]scar [Mm]ike\b", _keep("on our way")),
    (r"\b[Tt]ake point\b", _keep("lead the way")),
    (r"\b[Ss]tay frosty\b", _keep("stay alert")),
    (r"\b[Bb]e advised\b[,:]?(?: -)?", _keep("attention,")),
    (r"\bRV with\b", "meet up with"),
    (r"\bfor (immediate )?dustoff\b", r"for \1evacuation"),
    (r"\b[Dd]o you copy\b", _keep("do you hear me")), (r"\bYou copy\?", "You hear me?"),
    (r"\b[Hh]ow copy\b", _keep("do you hear me")),
    (r"\bI read you\b", "I hear you"),
    (r"\b[Tt]aking (?:a lot of |heavy )?fire\b", _keep("under heavy attack")),
    (r"\b[Tt]ook fire\b", _keep("were attacked")),
    (r"\b[Gg]limme\b", _keep("give me")),
    (r"^Request (?=you|additional|immediate)", "We request "), (r"(?<=[.!] )Request (?=you|additional|immediate)", "We request "),
    (r"\bwe're hit\b", "we've been hit"), (r"\bWe're hit\b", "We've been hit"),
    (r"\b(?:have|has|got) us out ?numbered\b", "outnumber us"), (r"\bout numbered\b", "outnumbered"),
    (r"\b([Bb])eat (?:them|em) back\b", lambda m: ("P" if m.group(1) == "B" else "p") + "ush them back"), (r"\bthe CP\b", "the command post"),
    (r"(?<=\d-\d) are down\b|(?<=[Tt]wo) are down\b|(?<=[Tt]hree) are down\b", " were shot down"),
    (r"\bLZ is hot\b", "landing zone is under attack"), (r"\breturn to your post\b", "return to your position"),
    (r"\b[Ii]ron sites\b", _keep("mechanical sights")),
    (r"\b[Gg]oing down at\b", _keep("crashing at")),
    (r"\bgrid square\b", "grid coordinates"),
    (r"\bSAM sites\b", "SAM batteries"),
    (r"\b[Bb]ridge-?layer\b", _keep("bridge-laying vehicle")),
    (r"\b[Bb]reaching\b(?= charge)", _keep("explosive")),
    (r"\b[Pp]lant(?= (?:the |a |some |your )?(?:C4|bombs?|charges?|explosives?|[Cc]laymores?|breaching|explosive)\b)",
     _keep("place")),
    (r"\b[Pp]lanted\b", _keep("placed")),
    (r"\b[Oo]n it\b(?=[.!])", _keep("taking care of it")),
    (r"\b[Yy]our call\b", _keep("your decision")),
    (r"(?:(?<=[.!?] )|(?<=, )|(?<=^))[Ss]tand ?by(?=\s*[.!]|$)", _keep("wait")),
    (r"\bHVT\b", "target"),
    (r"\bG-2\b", "intelligence"),
    (r"(?<=[,.]) [Oo]ver(?=[.!?]+(?:\s|$))", " câmbio"),
    (r"(?<=[a-z\d]) over\?(?=\s*$)", ", câmbio?"),
    (r"\b((?:[A-Z][a-z]+|\d-\d)(?: [\d-]+)?) out([.!])\s*$", r"\1, desligo\2"),
    (r"(?<=[.!] )[Oo]ut\.\s*$", "Desligo."),
    # Interface
    (r"\b[Kk]ick(?= [Pp]layer\b)", _keep("expel")), (r"\bKICK(?= PLAYER\b)", "EXPEL"),
    (r"\byour button layout\b", "the layout of the buttons"),
    (r"\bspawn\b", "respawn"), (r"\bspawning\b", "respawning"),
    (r"\bcontroller's sticks\b", "gamepad's analog sticks"), (r"\bcontroller\b", "gamepad"),
    (r"\bstick layout\b", "analog stick layout"), (r"\bview pitch\b", "vertical camera"),
    (r"\bAim Assist\b", "aim assistance"),
    (r"\bw/ ", "with "),
]]

# =============================================================================
# TROCA DE SUBSTANTIVO COM CONCORDÂNCIA
# =============================================================================
_F2M = {"a": "o", "as": "os", "da": "do", "das": "dos", "na": "no", "nas": "nos", "à": "ao", "às": "aos", "uma": "um",
        "umas": "uns", "pela": "pelo", "pelas": "pelos", "sua": "seu", "suas": "seus", "minha": "meu",
        "minhas": "meus", "nossa": "nosso", "nossas": "nossos", "esta": "este", "estas": "estes", "essa": "esse",
        "essas": "esses", "desta": "deste", "destas": "destes", "dessa": "desse", "dessas": "desses", "nesta": "neste",
        "nessa": "nesse", "aquela": "aquele", "aquelas": "aqueles", "daquela": "daquele", "naquela": "naquele",
        "várias": "vários", "muitas": "muitos", "poucas": "poucos", "duas": "dois", "nenhuma": "nenhum",
        "alguma": "algum", "algumas": "alguns", "todas": "todos", "toda": "todo", "outra": "outro",
        "outras": "outros", "nova": "novo", "novas": "novos", "boa": "bom", "boas": "bons", "bela": "belo",
        "belas": "belos", "primeira": "primeiro", "primeiras": "primeiros", "segunda": "segundo", "última": "último",
        "últimas": "últimos", "própria": "próprio", "próprias": "próprios", "múltiplas": "múltiplos",
        "numa": "num", "quantas": "quantos", "tantas": "tantos", "mesma": "mesmo", "ambas": "ambos"}
_M2F = {v: k for k, v in _F2M.items()}
_M2F["um"] = "uma"
_LEFT_RE = re.compile(rf"([{_L}]+)( +)$")
_RIGHT_ADJ = re.compile(rf"^( +)([{_L}]+(?:ad|id|in|os|iv|eir|ic|rm)(?:a|o)s?|necessári[ao]s?|múltipl[ao]s?|"
                        rf"extr[ao]s?|adversári[ao]s?|vermelh[ao]s?|amarel[ao]s?|alid[ao]s?|inimig[ao]s?|pesad[ao]s?|russ[ao]s?|nov[ao]s?)(?![{_L}])")


def _agree(before, after, to):
    """Artigos e adjetivos vizinhos passam para o gênero 'to' ('m' ou 'f')."""
    table = _F2M if to == "m" else _M2F
    head, tail = before, ""
    for _ in range(3):
        m = _LEFT_RE.search(head)
        if not m or m.group(1).lower() not in table:
            break
        # "a mais 2 mortes", "até a morte": a preposição "a" sozinha antes de palavra sem artigo não chega aqui
        head, tail = head[:m.start()], _match_case(m.group(1), table[m.group(1).lower()]) + m.group(2) + tail
    # "câmera de morte desativada": depois de "de" sem artigo, o adjetivo concorda com a palavra de antes
    m = None if re.search(r"\bde $", before) else _RIGHT_ADJ.match(after)
    if m:
        w = m.group(2)
        plural = w.lower().endswith("s")
        stem = w[:-2] if plural else w[:-1]
        end = ("o" if to == "m" else "a") + ("s" if plural else "")
        after = m.group(1) + stem + (end.upper() if w.isupper() else end) + after[m.end():]
    return head + tail, after


def swap_noun(text, rx, singular, plural, old_gender, new_gender):
    """Troca o substantivo achado por rx (singular ou plural conforme o "s" final), acertando artigo e adjetivo."""
    out, pos = "", 0
    while True:
        m = rx.search(text, pos)
        if not m:
            return out + text[pos:]
        word = m.group(0)
        new = _match_case(word.split()[0], plural if word.lower().split()[0].endswith("s") else singular)
        if word.isupper():
            new = new.upper()
        before, after = out + text[pos:m.start()], text[m.end():]
        if old_gender != new_gender:
            before, after = _agree(before, after, new_gender)
        out, text, pos = before + new, after, 0


def _w(rx):
    return re.compile(rf"(?<![{_L}])(?:{rx})(?![{_L}])", re.IGNORECASE)


# Logo depois vem um botão (com ou sem cor): [{+x}], &&1 ou ícone do Xbox 360
_BEFORE_BUTTON = r"(?=\s*[\uf000-\uf009]*\s*(?:\[\{|&&|[\ue001-\ue01f]))"

# (inglês exigido, inglês que anula, palavra errada, singular, plural, gênero errado, gênero certo, só interface)
_NOUN_FIXES = [(re.compile(a, re.I), re.compile(b, re.I) if b else None, _w(c), s, p, og, ng, ui)
               for a, b, c, s, p, og, ng, ui in [
    (r"\bmatch(?:es)?\b", None, r"correspondências?", "partida", "partidas", "f", "f", False),
    (r"\bmag(?:azine)?s?\b", None, r"revistas?", "carregador", "carregadores", "f", "m", False),
    (r"\bmouse\b", None, r"ratos?", "mouse", "mouses", "m", "m", False),
    (r"\bparty\b", r"\blan party\b", r"festas?", "grupo", "grupos", "f", "m", True),
    (r"\blobb(?:y|ies)\b", None, r"lobb(?:y|ys|ies)|saguão|saguões", "sala", "salas", "m", "f", True),
    (r"\bplaylists?\b", None, r"playlists?", "lista de jogos", "listas de jogos", "f", "f", True),
    (r"\bclass(?:es)?\b", r"\b(?:history|in|through|english|math) class\b", r"aulas?|turmas?", "classe", "classes", "f", "f", False),
    (r"\battachments?\b", None, r"anexos?", "acessório", "acessórios", "m", "m", False),
    (r"\bspawn", None, r"desovas?", "reaparecimento", "reaparecimentos", "f", "m", False),
    (r"\bperks?\b", None, r"perks?", "vantagem", "vantagens", "m", "f", False),
    (r"\bdriver\b", None, r"motoristas?", "driver", "drivers", "m", "m", True),
    (r"\brespawn", None, r"respawns?", "reaparecimento", "reaparecimentos", "m", "m", False),
    (r"\bcontrollers?\b", r"air traffic", r"controlador(?:es)?|gamepads?", "controle", "controles", "m", "m", True),
    (r"\bcourse\b", r"\bof course\b", r"cursos?", "percurso", "percursos", "m", "m", False),
    (r"\borders\b", None, r"pedidos?", "ordem", "ordens", "m", "f", False),
    (r"\barmor\b", r"body armor|armor[ -]piercing", r"armaduras?", "blindado", "blindados", "f", "m", False),
    (r"\bbirds?\b", r"like a bird|little bird", r"pássaros?", "helicóptero", "helicópteros", "m", "m", False),
    (r"\btangos?\b", None, r"tangos?", "alvo", "alvos", "m", "m", False),
    (r"\bsmoke", None, r"fumos?", "fumaça", "fumaças", "m", "f", False),
    (r"\bfrags?\b", None, r"fragmentos?", "granada", "granadas", "m", "f", False),
    (r"\bthermite\b", None, r"termites?", "termita", "termitas", "m", "f", False),
    (r"\bteams?\b", None, r"equipas?", "equipe", "equipes", "f", "f", False),
    (r"\bbreach", None, r"violaç(?:ão|ões)", "invasão", "invasões", "f", "f", False),
    (r"\bUAVs?\b", None, r"UAVs?", "VANT", "VANTs", "m", "m", False),
    (r"\bsentry guns?\b", None, r"metralhadoras? (?:de )?sentinelas?|sentry guns?", "sentinela", "sentinelas", "f", "f", False),
    (r"\bkill ?streaks?\b", None, r"(?:série|sequência)s? de (?:mortes|abates|eliminações)",
     "série de baixas", "séries de baixas", "f", "f", False),
    (r"\bkill ?streaks?\b", None, r"kill ?streaks?", "série de baixas", "séries de baixas", "m", "f", False),
    (r"\bshotguns?\b", None, r"espingardas?", "escopeta", "escopetas", "f", "f", False),
]]
# (inglês exigido, inglês que anula, português errado, troca, só interface)
_TEXT_FIXES = [(re.compile(a, re.I), re.compile(b, re.I) if b else None, re.compile(c), d, ui) for a, b, c, d, ui in [
    (r"\bbreach", None, r"\bviolar\b", "invadir", False), (r"\bbreach", None, r"\bViolar\b", "Invadir", False),
    (r"\bbreach", None, r"\bviolando\b", "invadindo", False), (r"\bbreach", None, r"\bViolando\b", "Invadindo", False),
    (r"\bspawn", None, r"\bdesovar\b", "reaparecer", False),
    (r"\badvised\b", None, r"\bEstejam? (?:avisad[oa]s?|cientes?)(?: de que)?[,:]?", "Atenção:", False),
    (r"\badvised\b", None, r"\bestejam? (?:avisad[oa]s?|cientes?)(?: de que)?[,:]?", "atenção:", False),
    (r"\bfriendly fire\b", None, r"\b[Ff]ogo amistoso\b", "fogo amigo", False),
    (r"\bfriendl(?:y|ies)\b", None, r"\b(?:amistosos|amigáveis)\b", "aliados", False),
    (r"\bheartbeat sensors?\b", None, r"\bSensor de batimentos? cardíacos?\b", "Sensor de pulsação", False),
    (r"\bheartbeat sensors?\b", None, r"\bsensor de batimentos? cardíacos?\b", "sensor de pulsação", False),
    (r"\bflash ?bang|\bflash grenade", r"\bstun\b", r"\b([Gg])ranada(s?) de (?:atordoamento|choque|flash)\b", r"\1ranada\2 de luz", False),
    (r"\boscar mike\b", None, r"\b([Ee]stamos|[Ss]omos|[Ee]stou) (?:em |de |a |na )?Oscar Mike\b",
     lambda m: ("Estamos" if m.group(1)[0].isupper() else "estamos") + " a caminho", False),
    (r"\boscar mike\b", None, r"\bOscar Mike\b", "a caminho", False),
    (r"\broger\b", None, r"(?<!Jolly )\bRog(?:er|ério)\b", "Entendido", False),
    (r"\bout[.!]\s*$", None, r",? fim d[ea] transmissão(?=[.!]\s*$)", ", desligo", False),
    (r"\b(?:solid )?copy\b", None, r"^((?:[\uf000-\uf009][^:]{1,40}: ?[\uf000-\uf009])?)(?:Recebido|Copiado)\b", r"\1Entendido", False),
    (r"\bpredator drone\b", None, r"\bdrones? VANT\b", "VANT", False),
    (r"\bfire ?teams?\b", None, r"\b([Ee]quipes?) de (?:fogo|tiro)\b", r"\1 de ataque", False),
    (r"\bdanger close\b", None, r"\bperigo iminente\b", "perigo próximo", False),
    (r"\bmove your ass\b", None, r"\b([Mm])exe essa\b", r"\1exa-se", False),
    (r"\bfast[ -]movers\b", None, r"\bcaras velozes\b", "caças", False),
    (r"\bgo prone\b", None, r"\b(?:se deitar|deitar-se|ficar deitado|deitar)(?: no chão)?\b", "ficar de bruços", False),
    (r"\blan party\b", None, r"\b(?:LAN Party|[Ff]esta (?:de |da |em )?LAN)\b", "Rede Local", False),
    (r"\bsplit ?screen\b", None, r"\b[Ss]plit ?screen\b", "tela dividida", False),
    (r"\blittle birds\b", None, r"\b(?:passarinhos|pequenos pássaros|Little Birds)\b", "helicópteros Esquilo", False),
    (r"\bgrenade launchers?\b", None, r"\blançador(?:es)? de granadas?\b", "lança-granadas", False),
    (r"\bgrenade launchers?\b", None, r"\bLançador(?:es)? de granadas?\b", "Lança-granadas", False),
    (r"\bsticks\b", None, r"\b(?:manípulos|bastões|botões)(?: analógicos)?\b", "analógicos", True),
    (r"\blobby\b", None, r"\bSala do jogo fechado\b", "Sala do jogo fechada", True),
    (r"\bhunt them down\b", None, r"\b[Cc]a[çc][ea]m?-n?os\b", "cacem todos", False),
    (r"\buse\b", None, r"^( *)Usar" + _BEFORE_BUTTON, r"\1Use", False),
    (r"\bthis is\b", None, r"\bEst[ea] é (?:o |a )?(?=[A-Z])", "Aqui é ", False),
    (r"\bthis is\b", None, r"\best[ea] é (?:o |a )?(?=[A-Z])", "aqui é ", False),
    (r"\bfor(?:e)?grip\b", None, r"\bPunho dianteiro\b", "Empunhadura frontal", False),
    (r"\bfor(?:e)?grip\b", None, r"\bpunho dianteiro\b", "empunhadura frontal", False),
    (r"\bpress\b", None, r"\bImprensa\b", "Pressione", False),
    (r"\bhardened\b", None, r"\b(?:Endurecid[oa]|Experiente|Hardened)\b", "Casca-Grossa", True),
    (r"\bhost\b", None, r"\banfitrião\b", "host", True),
    (r"\bplay\b", None, r"\bbrincar\b", "jogar", True),
    (r"\bsharpish\b", None, r"\bcom cuidado\b", "depressa", False),
    # "Press ^3&&1^7" = "Aperte", "Press and hold ^3&&1^7" = "Segure", como no resto da tradução do MW2 (189 de 295)
    (r"\bhold\b", None, r"\b(?:Pressione e mantenha|Mantenha) (?:pressionad(?:o|os|a|as)|apertad[oa]s?)(?: (?:o|os) bot(?:ão|ões))?(?: o)?" + _BEFORE_BUTTON, "Segure", False),
    (r"\bhold\b", None, r"\b(?:pressione e mantenha|mantenha) (?:pressionad(?:o|os|a|as)|apertad[oa]s?)(?: (?:o|os) bot(?:ão|ões))?(?: o)?" + _BEFORE_BUTTON, "segure", False),
    (r"\bpress and hold\b", None, r"\b(?:Pressione|Aperte) e segure" + _BEFORE_BUTTON, "Segure", False),
    (r"\bpress and hold\b", None, r"\b(?:pressione|aperte) e segure" + _BEFORE_BUTTON, "segure", False),
    (r"\bpress\b", None, r"\bPressione" + _BEFORE_BUTTON, "Aperte", False),
    (r"\bpress\b", None, r"\bpressione" + _BEFORE_BUTTON, "aperte", False),
]]
# (estes têm tradução: "The Talmud", "General MacArthur", "Voltaire, French writer")
_AUTHOR_TITLE_RE = re.compile(r"^(?:The|General|President|Senator|Admiral|Colonel|Pope|King|Unknown|Old|U\.S\.|US)\b|,|proverb",
                              re.I)
_DECIMAL_EN = re.compile(r"(?<![\d.])\.(\d{2,3})\b")
_NAMES_ACCENT = [(re.compile(rf"(?<![{_L}])" + a + rf"(?![{_L}])"), b) for a, b in [
    ("Ramírez", "Ramirez"), ("Kamárov", "Kamarov"), ("Vassíli", "Vasili"), ("Zakháev", "Zakhaev"), ("Nicolau", "Nikolai"), ("Zodíacos", "Zodiacs")]]


def hide_colors(text):
    """"^7Hit" -> um caractere especial + "Hit": o 7 colado contava como letra e a 1ª palavra escapava das regras.
    (U+F000: os ícones do Xbox 360 já usam U+E001-U+E01F.)"""
    return re.sub(r"\^(\d)", lambda m: chr(0xF000 + int(m.group(1))), text)


def show_colors(text):
    return re.sub("[\uf000-\uf009]", lambda m: f"^{ord(m.group(0)) - 0xF000}", text)


def plain_english(text):
    """Google: gíria de rádio trocada por inglês comum antes do envio."""
    text = hide_colors(text)
    for rx, repl in GOOGLE_PLAIN_ENGLISH:
        text = rx.sub(repl, text)
    return show_colors(text)


def fix_by_source(src, out, kind="dialogue"):
    """Acerta a tradução de uma linha olhando o inglês dela. kind: 'dialogue', 'ui' ou 'game'."""
    if not src or not out:
        return out
    full_src, src, out = src, hide_colors(src), hide_colors(out)
    ui = kind == "ui"
    for need, veto, rx, sing, plur, og, ng, only_ui in _NOUN_FIXES:
        if (ui or not only_ui) and need.search(src) and not (veto and veto.search(src)):
            out = swap_noun(out, rx, sing, plur, og, ng)
    for need, veto, rx, repl, only_ui in _TEXT_FIXES:
        if (ui or not only_ui) and need.search(src) and not (veto and veto.search(src)):
            out = rx.sub(repl, out)
    for rx, name in _NAMES_ACCENT:
        if name in src:
            out = rx.sub(name, out)
    src, out = full_src, show_colors(out)
    # Citação da tela de morte: o travessão e o nome do autor ficam ("- Francis Bacon" virava "-Francisco Bacon")
    m = re.search(r'" - ([^"]+)$', src)
    if m:
        out = re.sub(r'" ?- ?(?=[^" -][^"]*$)', '" - ', out)
        author = m.group(1)
        if " " in author and not _AUTHOR_TITLE_RE.search(author):
            out = re.sub(r'(?<=" - )[^"]+$', lambda _m: author, out)
    # A tradução começa com maiúscula quando o inglês começa
    if re.match(r"(?:\^\d[^:^\n]{1,40}: ?\^7)?[A-Z]", src):
        out = re.sub(rf"^(\^\d[^:^\n]{{1,40}}: ?\^7)?([a-zà-ÿ])(?=[{_L}])",
                     lambda m: (m.group(1) or "") + m.group(2).upper(), out)
    # Continuação de uma frase ("please reinsert the controller and" / "click to continue.")
    if kind == "ui" and re.match(r"[a-z]+ [a-z]", src):
        out = re.sub(r"^[A-ZÀ-Ý](?=[a-zà-ÿ]+ [a-zà-ÿ])", lambda m: m.group(0).lower(), out)
    # Calibre: ".50 cal", "USP .45" (os motores liam como número decimal: "0,50", "0,45")
    for m in _DECIMAL_EN.finditer(src):
        if m.group(1) == "44":
            continue  # "Magnum 0.44" é a forma usada no projeto
        out = re.sub(rf"(?<![\d.,])0?[,.]{m.group(1)}\b", "." + m.group(1), out)
    return fix_portuguese(out)


def fix_portuguese(out):
    """Português de Portugal -> brasileiro."""
    out = hide_colors(out)
    for rx, repl in LUSO_TO_BR:
        out = rx.sub(repl, out)
    return show_colors(out)


# =============================================================================
# ARTIGO ANTES DE NOME COM TRADUÇÃO FIXA ("um Companhia Shadow")
# =============================================================================
_FEM_HEADS = {"sentinela", "sentinelas", "torreta", "torretas", "passagem", "granada", "granadas", "série", "séries",
              "caixa", "caixas", "equipe", "vantagem", "vantagens", "mina", "minas", "mira", "miras",
              "autorreanimação", "inserção", "maleta", "bolsa", "espingarda", "metralhadora", "metralhadoras",
              "submetralhadora", "pistola", "empunhadura", "câmera", "faca", "medalha", "bomba", "bombas", "força",
              "zona", "companhia", "força-tarefa", "águia", "última", "caçada", "arma", "armas", "escopeta", "carga"}
_MASC_HEADS = {"míssil", "mísseis", "comandante", "poço", "pacote", "pacotes", "helicóptero", "drone", "drones", "vant", "anti-vant",
               "colete", "escudo", "lançador", "ataque", "juggernaut", "arsenal", "sensor", "bloqueador", "radar",
               "ponto", "silenciador", "carregador", "fuzil", "rifle", "cabo", "sargento", "capitão", "general",
               "carregadores", "abate", "abates", "saque", "sistema", "reconhecimento", "supressor"}


def fix_article(out, name):
    """Artigo com o gênero do nome do glossário: "um Sentinela Automática" -> "uma Sentinela Automática"."""
    head = re.match(rf"[{_L}-]+", name or "")
    head = head.group(0).lower() if head else ""
    table = _M2F if head in _FEM_HEADS else _F2M if head in _MASC_HEADS else None
    if table is None:
        return out
    plural = head.endswith("s")

    def _sub(m):
        art = m.group(1).lower()
        new = table.get(art)
        if not new or art.endswith("s") != plural:
            return m.group(0)
        return _match_case(m.group(1), new) + m.group(2)
    return re.sub(rf"(?<![{_L}])([{_L}]+)( +)(?={re.escape(name)}(?![{_L}]))", _sub, out)


# =============================================================================
# RESPOSTA QUE VOLTOU EM INGLÊS
# =============================================================================
_EN_FUNCTION = re.compile(r"\b(?:the|is|are|was|were|my|your|our|with|this|that|have|has|you|we|they|and|not|to|of|"
                          r"it|where's|what's|who's|i'm|we're|will|for|from|be|in|on|at)\b", re.IGNORECASE)


def came_back_in_english(src, out):
    """A IA devolveu a frase como foi ("My war ends with you."), com pelo menos duas palavras gramaticais inglesas."""
    def norm(t):
        return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()
    return norm(src) == norm(out) and len(set(w.lower() for w in _EN_FUNCTION.findall(out))) >= 2


def untranslated_ui(src, out):
    """O Google devolveu um aviso do sistema como foi ("LOADING UPDATE", "Failed to access HDD."). Títulos com
    maiúsculas ("Rio de Janeiro", "Sniper Fi") podem ser nomes e não contam."""
    words = re.findall(r"[A-Za-z]{3,}", src)
    if len(words) < 2 or src.strip().casefold() != out.strip().casefold():
        return False
    return src.isupper() or any(w.islower() for w in words)
