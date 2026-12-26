# -*- coding: utf-8 -*-
"""
xbox_fastfile.py — leitura e reinjeção de textos (localize) nos FastFiles do Call of Duty: Modern Warfare 2
(2009, motor IW4) de Xbox 360.

Formato do .ff (Xbox 360, campanha/Special Ops, sem assinatura), tudo big-endian:
    0x00 "IWffu100"            0x08 versão u32 (0x10D = 269)
    0x0C allowOnlineUpdate u8  0x0D fileCreationTime (FILETIME, 8 bytes)
    0x15 region u32            0x19 entryCount u32, depois entryCount * 12 bytes de entradas de streaming de
                               imagens {arquivo imagefileN.pak, início, fim} (não apontam para este .ff)
    depois: fileSize u32 (tamanho deste .ff no disco) e maxFileSize u32
    depois: UM único fluxo zlib (78 DA) com a zone inteira, até o fim do arquivo. (No PS3 são blocos de 64 KB.)
Os .ff do multiplayer (mp_*.ff, *_mp.ff) têm a marca "IWff0100"/"IWffs100" e assinatura RSA: o jogo só aceita os
originais, por isso este motor não os altera.

Zone (big-endian), cabeçalho de 0x20 bytes (no PS3 são 0x24, com um bloco a mais):
    0x00 size (bytes do stream depois do cabeçalho)   0x04 externalSize
    0x08 blockSize[6]  (3 = bloco onde ficam os textos e o buffer do rawfile final; os outros não mudam)
    0x20 XAssetList {scriptStringCount, scriptStrings, assetCount, assets}
    0x30 ponteiros/strings dos script strings, XAsset[assetCount] {type, ptr}, depois os assets em ordem.

Tipos de asset do IW4 no Xbox 360 (um a menos que no PS3): 0x19 localize, 0x22 rawfile, 0x23 stringtable.

LocalizeEntry: struct {char* value; char* name}; as strings vão para o bloco 3, contíguas e sem alinhamento.
Ponteiro -1 = string em linha no stream; outro valor = alias para uma string já carregada:
endereço = ((v - 1) & 0x0FFFFFFF) dentro do bloco (v - 1) >> 28.

RawFile: struct {char* name; int compressedLen; int len; char* buffer} (16 bytes). Toda zone termina com um
rawfile de tamanho 0 (nome = nome da zone): o buffer dele (len + 1 bytes) é a ÚLTIMA coisa do bloco 3.

Estratégia de reinjeção (nenhum ponteiro de outro asset muda):
  1. Cada grupo contíguo de entradas localize ocupa exatamente os mesmos bytes no bloco 3 de antes: as chaves
     continuam em linha e o espaço das strings em inglês é redistribuído entre as traduções que cabem.
  2. As traduções que não cabem viram alias para o buffer do rawfile final, que é aumentado (e o tamanho do
     bloco 3 e o 'size' do cabeçalho junto).
  3. Strings que outros assets comprovadamente apontam (quando dá para saber o endereço do grupo) ficam fixas.
"""
import hashlib
import os
import re
import struct
import zlib

FF_MAGIC = b"IWffu100"
FF_VERSION_MW2 = 0x10D
FF_MAGIC_SIGNED = b"IWff0100"
STREAM_ENTRY_SIZE = 12
HEADER_SIZE = 0x20
ASSET_LOCALIZE = 0x19
ASSET_RAWFILE = 0x22
ASSET_STRINGTABLE = 0x23
VIRTUAL = 3                 # bloco dos textos (no IW4 de Xbox 360)
NUM_BLOCKS = 6
ZLIB_LEVEL = 9              # o jogo original usa zlib nível 9 (78 DA)
BLOCK_SHIFT = 28
OFFSET_MASK = (1 << BLOCK_SHIFT) - 1
PTR_INLINE = 0xFFFFFFFF
PTR_INSERT = 0xFFFFFFFE
RAWFILE_STRUCT = 16
TEXT_ENCODING = "windows-1252"
SUBTITLE_TABLE = "video/subtitles.csv"    # no MW2 de Xbox 360 fica no common.ff

_KEY_RE = re.compile(rb"^[A-Z0-9][ -~]*$")


class XboxFastFileError(ValueError):
    pass


# =====================================================================================
# Cabeçalho do .ff e compressão
# =====================================================================================
class FFHeader(object):
    """Cabeçalho estendido do .ff do MW2 de Xbox 360 (tudo até o fluxo comprimidos)."""
    __slots__ = ("prefix", "version", "file_size", "max_size", "data_start", "entry_count")

    def __init__(self, prefix, version, file_size, max_size, data_start, entry_count):
        self.prefix, self.version = prefix, version
        self.file_size, self.max_size = file_size, max_size
        self.data_start, self.entry_count = data_start, entry_count


def parse_ff_header(ff_bytes):
    magic = bytes(ff_bytes[:8])
    if magic == FF_MAGIC_SIGNED:
        raise XboxFastFileError("Este .ff é do multiplayer do Xbox 360 e tem assinatura digital: não dá para alterá-lo.")
    if magic != FF_MAGIC:
        raise XboxFastFileError("Não é um FastFile de Xbox 360 (cabeçalho IWffu100 ausente).")
    if len(ff_bytes) < 0x27:
        raise XboxFastFileError("Arquivo .ff curto demais.")
    version = struct.unpack_from(">I", ff_bytes, 8)[0]
    if version != FF_VERSION_MW2:
        raise XboxFastFileError(
            "Versão do .ff = 0x%X; o MW2 de Xbox 360 usa 0x%X. Este arquivo não é do Modern Warfare 2 de Xbox 360."
            % (version, FF_VERSION_MW2))
    entry_count = struct.unpack_from(">I", ff_bytes, 0x19)[0]
    if entry_count > 1000000:
        raise XboxFastFileError("Cabeçalho do .ff inválido (quantidade de entradas absurda).")
    q = 0x1D + STREAM_ENTRY_SIZE * entry_count
    if q + 10 > len(ff_bytes):
        raise XboxFastFileError("Cabeçalho do .ff truncado ou de outra plataforma.")
    if ff_bytes[q + 8] != 0x78 or ((ff_bytes[q + 8] << 8) | ff_bytes[q + 9]) % 31:
        raise XboxFastFileError("Este .ff não é de Xbox 360 (o fluxo zlib não está onde deveria). "
                                "Pode ser a versão de PS3 ou de PC.")
    file_size, max_size = struct.unpack_from(">II", ff_bytes, q)
    return FFHeader(bytes(ff_bytes[:q]), version, file_size, max_size, q + 8, entry_count)


def decompress_ff_bytes(ff_bytes):
    """Devolve (cabeçalho, zone descomprimida)."""
    hdr = parse_ff_header(ff_bytes)
    d = zlib.decompressobj()
    try:
        zone = d.decompress(memoryview(ff_bytes)[hdr.data_start:])
    except zlib.error as e:
        raise XboxFastFileError("Falha ao descomprimir o .ff: %s" % e)
    if not d.eof:
        raise XboxFastFileError("Arquivo .ff truncado (o fluxo comprimido não termina).")
    return hdr, zone


def decompress_ff(path):
    with open(path, "rb") as f:
        return decompress_ff_bytes(f.read())


def build_ff_bytes(header, zone, level=ZLIB_LEVEL):
    """Monta o .ff: cabeçalho original + tamanhos + zone num único fluxo zlib. fileSize recebe o tamanho final;
    maxFileSize mantém a mesma folga do original (o jogo a usa para o streaming das imagens)."""
    comp = zlib.compress(zone, level)
    size = len(header.prefix) + 8 + len(comp)
    max_size = max(size, header.max_size + (size - header.file_size))
    return b"".join((header.prefix, struct.pack(">II", size, max_size), comp))


# =====================================================================================
# Parser da zone
# =====================================================================================
def _u32(z, o):
    return struct.unpack_from(">I", z, o)[0]


def is_alias(v):
    return v not in (0, PTR_INLINE, PTR_INSERT) and ((v - 1) >> BLOCK_SHIFT) == VIRTUAL


def is_any_alias(v):
    return v not in (0, PTR_INLINE, PTR_INSERT) and ((v - 1) >> BLOCK_SHIFT) < NUM_BLOCKS


def alias_offset(v):
    return (v - 1) & OFFSET_MASK


def make_alias(offset):
    return ((VIRTUAL << BLOCK_SHIFT) | offset) + 1


class LocEntry(object):
    """Uma entrada localize no stream. 'key' = bytes da chave quando ela está em linha; None quando a chave é
    um ponteiro (kptr) para uma string que outro asset já carregou (o nome é resolvido depois: 'rkey')."""
    __slots__ = ("pos", "vptr", "text", "key", "kptr", "rkey", "end", "run", "idx")

    def __init__(self, pos, vptr, text, key, end, kptr=PTR_INLINE):
        self.pos, self.vptr, self.text, self.key, self.end = pos, vptr, text, key, end
        self.kptr = kptr
        self.rkey = key.decode("latin-1") if key is not None else None
        self.run = self.idx = None

    @property
    def key_str(self):
        if self.rkey is not None:
            return self.rkey
        return "__CHAVE_PONTEIRO_%08X" % self.kptr

    @property
    def key_resolved(self):
        return self.rkey is not None


_TEXT_BAD = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _try_entry(z, p, allow_key_alias=False):
    if p < 0 or p + 8 > len(z):
        return None
    v, n = struct.unpack_from(">II", z, p)
    if n != PTR_INLINE and not (allow_key_alias and is_alias(n)):
        return None
    q = p + 8
    text = None
    if v == PTR_INLINE:
        e = z.find(b"\0", q, q + 32768)
        if e < 0:
            return None
        text = z[q:e]
        q = e + 1
    elif not (v == 0 or is_alias(v)):
        return None
    if n != PTR_INLINE:
        # chave por ponteiro: só aceita se o valor for um texto legível (evita falso positivo)
        if text is None or not text or _TEXT_BAD.search(text):
            return None
        return LocEntry(p, v, text, None, q, kptr=n)
    e = z.find(b"\0", q, q + 300)
    if e < 0:
        return None
    k = z[q:e]
    if len(k) < 2 or not _KEY_RE.match(k):
        return None
    return LocEntry(p, v, text, k, e + 1)


def _parse_n(z, p, n):
    out = []
    q = p
    for i in range(n):
        e = _try_entry(z, q, allow_key_alias=True)
        if e is None:
            return None
        out.append(e)
        q = e.end
    if all(e.key is None for e in out):
        return None
    return out


class Zone(object):
    """Zone do MW2 de Xbox 360 descompactada (somente o necessário para os textos)."""

    def __init__(self, data):
        self.data = data
        z = data
        if len(z) < 0x40:
            raise XboxFastFileError("Zone curta demais.")
        self.size = _u32(z, 0)
        self.blocks = [_u32(z, 8 + 4 * i) for i in range(NUM_BLOCKS)]
        ssc, ssp, ac, ap = struct.unpack_from(">IIII", z, HEADER_SIZE)
        if ac == 0 or ac > 200000 or ap != PTR_INLINE or ssc > 200000:
            raise XboxFastFileError("Lista de assets inválida: o arquivo não parece uma zone do MW2 de Xbox 360.")
        self.stream_end = self.size + HEADER_SIZE              # fim do stream
        if self.stream_end > len(z):
            raise XboxFastFileError("Tamanho da zone no cabeçalho maior que os dados descompactados.")
        p = HEADER_SIZE + 16
        if ssp == PTR_INLINE and ssc:
            ptrs = struct.unpack_from(">%dI" % ssc, z, p)
            p += 4 * ssc
            for x in ptrs:
                if x == PTR_INLINE:
                    p = z.index(b"\0", p) + 1
        self.types = list(struct.unpack_from(">%dI" % (2 * ac), z, p)[0::2])
        p += 8 * ac
        self.assets_start = p
        self.assets_end = self.stream_end                      # no MW2 de Xbox 360 não há dados adiados no fim
        self.runs = self._match_runs()
        self.final_rawfile = self._find_final_rawfile()
        self.tables = self._parse_stringtables()
        self.sub_table = next((t for t in self.tables if t["name"] == SUBTITLE_TABLE), None)

    # --- grupos de localize -----------------------------------------------------------
    def _type_runs(self):
        runs = []
        prev = None
        for t in self.types:
            if t == ASSET_LOCALIZE:
                if prev == ASSET_LOCALIZE:
                    runs[-1] += 1
                else:
                    runs.append(1)
            prev = t
        return runs

    def _match_runs(self):
        z = self.data
        pos = self.assets_start
        result = []
        marker = b"\xff\xff\xff\xff"
        for n in self._type_runs():
            found = None
            search = pos
            while True:
                m = z.find(marker, search, self.assets_end)
                if m < 0:
                    break
                for p in (m - 4, m):
                    if p >= pos:
                        ents = _parse_n(z, p, n)
                        # o byte (ou os bytes) logo antes do grupo pode ser 0xFF, do asset anterior: aí a busca acha
                        # o grupo cedo demais e o 1º texto parece começar com "\xff" (ex.: favela.ff). Avança até o
                        # começo de verdade; gravar no lugar errado trava o jogo.
                        while ents and ents[0].text is not None and ents[0].text[:1] == b"\xff":
                            later = _parse_n(z, p + 1, n)
                            if not later:
                                break
                            p, ents = p + 1, later
                        if ents and (n > 1 or ents[0].text is not None):
                            found = ents
                            break
                if found:
                    break
                search = m + 1
            if not found:
                raise XboxFastFileError(
                    "Não foi possível localizar um grupo de %d textos (localize) na zone." % n)
            ri = len(result)
            for i, e in enumerate(found):
                e.run, e.idx = ri, i
            result.append(found)
            pos = found[-1].end
        return result

    def entries(self):
        for r in self.runs:
            for e in r:
                yield e

    # --- rawfile final ------------------------------------------------------------------
    def _find_final_rawfile(self):
        """Localiza o último asset (rawfile): [nome][compressedLen][len][buffer=-1][nome em linha?][buffer]
        cujo buffer termina exatamente no fim do stream."""
        if self.types[-1] != ASSET_RAWFILE:
            raise XboxFastFileError("O último asset da zone não é um rawfile: formato inesperado.")
        z = self.data
        end = self.assets_end
        lo = max(self.assets_start, end - 0x4000000)
        hi = end
        while True:
            m = z.rfind(b"\xff\xff\xff\xff", lo, hi)
            if m < 0:
                break
            hi = m + 3
            p = m - 12
            if p < lo:
                continue
            nptr, clen, ln, bptr = struct.unpack_from(">IIII", z, p)
            if bptr != PTR_INLINE or ln > 0x4000000 or clen > 0x4000000:
                continue
            q = p + RAWFILE_STRUCT
            name = None
            if nptr == PTR_INLINE:
                e = z.find(b"\0", q, min(end, q + 512))
                if e < 0:
                    continue
                name = z[q:e]
                q = e + 1
            elif not is_any_alias(nptr):
                continue
            bufsize = clen if clen else ln + 1
            if q + bufsize == end:
                if clen:
                    raise XboxFastFileError("O rawfile final da zone está comprimido: formato inesperado.")
                return {"pos": p, "nameptr": nptr, "name": name, "len": ln, "buf": q}
        raise XboxFastFileError("Rawfile final da zone não encontrado.")

    # --- chaves por ponteiro ------------------------------------------------------------
    def resolve_keys(self, en_reference=None):
        """Dá nome às entradas cuja chave é um ponteiro para uma string carregada por outro asset. Usa o inglês
        de referência (PC): a chave cujo texto em inglês é igual ao valor da entrada e cujo nome existe como
        string nesta zone. Sem candidato único, a entrada fica sem nome (e nunca é traduzida)."""
        pending = [e for e in self.entries() if e.key is None and e.rkey is None]
        if not pending or not en_reference:
            return
        if getattr(self, "_en_index_src", None) is not en_reference:
            idx = {}
            for k, v in en_reference.items():
                idx.setdefault(v.encode(TEXT_ENCODING, "replace"), []).append(k)
            self._en_index, self._en_index_src = idx, en_reference
        used_by_run = {}
        for e in self.entries():
            if e.rkey is not None:
                used_by_run.setdefault(e.run, set()).add(e.rkey)
        z = self.data
        for e in pending:
            cands = [k for k in self._en_index.get(e.text, ()) if k not in used_by_run.get(e.run, ())]
            if len(cands) > 1:
                cands = [k for k in cands if z.find(k.encode("latin-1") + b"\0") >= 0]
            if len(cands) == 1:
                e.rkey = cands[0]
                used_by_run.setdefault(e.run, set()).add(e.rkey)

    # --- âncoras (endereço no bloco 3 do início de cada grupo) --------------------------
    @staticmethod
    def run_layout(run):
        """Posições relativas (no bloco 3) de cada string do grupo: lista de (rel, 'v'|'k', entrada)."""
        mem = 0
        out = []
        for e in run:
            if e.text is not None:
                out.append((mem, "v", e))
                mem += len(e.text) + 1
            if e.key is not None:
                out.append((mem, "k", e))
                mem += len(e.key) + 1
        return out, mem

    def anchors(self, en_reference=None):
        """Endereço absoluto do início de cada grupo, quando dá para deduzir (None quando não dá).
        Usa os aliases das próprias entradas: o endereço certo é o que faz TODOS caírem no início de uma
        string de valor cujo texto bate com o inglês de referência (quando informado)."""
        cache = getattr(self, "_anchor_cache", None)
        if cache is not None and cache[0] is en_reference:
            return list(cache[1])
        self.resolve_keys(en_reference)
        aliases = [(e, alias_offset(e.vptr)) for e in self.entries() if is_alias(e.vptr)]
        layouts = [self.run_layout(run) for run in self.runs]
        # células da tabela de legendas: aliases vindos de depois de todos os grupos que ficam antes dela
        table_pos = self.sub_table["pos"] if self.sub_table else -1
        # só a coluna do texto (a última: filme, início, fim, texto) serve de evidência; as células de tempo
        # apontam para números curtos espalhados pela zone e coincidem fácil com inícios de strings
        ext = []
        all_ext = []
        if self.sub_table:
            cols = self.sub_table["cols"]
            ext = [off for ci, off in self.table_aliases() if ci % cols == cols - 1]
        all_ext = [off for t, _ci, off in self.table_cells()]
        limit = self.blocks[VIRTUAL]
        cand = []
        for ri, run in enumerate(self.runs):
            lay, size = layouts[ri]
            vstarts = [(rel, e) for rel, kind, e in lay if kind == "v"]
            counts, refok = {}, {}
            for e, off in aliases:
                if e.run < ri:
                    continue            # um alias só aponta para strings carregadas antes dele
                ref = en_reference.get(e.key_str) if en_reference else None
                ref_raw = ref.encode(TEXT_ENCODING, "replace") if ref is not None else None
                for rel, tgt in vstarts:
                    if tgt.run == e.run and tgt.idx >= e.idx:
                        continue
                    a = off - rel
                    if a < 0 or a + size > limit:
                        continue
                    counts.setdefault(a, set()).add(off)
                    if ref_raw is not None and ref_raw == tgt.text:
                        refok[a] = refok.get(a, 0) + 1
            if ext and run[-1].end <= table_pos:
                vrels = [rel for rel, _e in vstarts]
                for off in ext:
                    for rel in vrels:
                        a = off - rel
                        if a >= 0 and a + size <= limit:
                            counts.setdefault(a, set()).add(off)
            # exige consistência: ao menos 2 aliases, ou 1 confirmado pelo texto de referência
            ok = [(a, len(c)) for a, c in counts.items() if len(c) >= 2 or refok.get(a, 0) >= 1]
            ok.sort(key=lambda ac: (-ac[1], -refok.get(ac[0], 0), ac[0]))
            cand.append(ok)

        def choose(banned):
            # escolha global: as evidências mais fortes primeiro; cada grupo novo tem que respeitar a ordem
            # (bloco 3 cresce junto com o stream) e não se sobrepor aos grupos já ancorados
            allc = []
            for ri in range(len(self.runs)):
                for a, c in cand[ri]:
                    if (ri, a) not in banned:
                        allc.append((c, ri, a))
            allc.sort(key=lambda t: (-t[0], t[1], t[2]))
            out = [None] * len(self.runs)
            for c, ri, a in allc:
                if out[ri] is not None:
                    continue
                size = layouts[ri][1]
                fits = True
                for rj, aj in enumerate(out):
                    if aj is None:
                        continue
                    if rj < ri and a < aj + layouts[rj][1]:
                        fits = False
                        break
                    if rj > ri and a + size > aj:
                        fits = False
                        break
                if fits:
                    out[ri] = a
            return out

        banned = set()
        out = choose(banned)
        # validação: todo alias que cai dentro de um grupo ancorado tem que acertar o início de uma string
        # carregada antes dele; senão a âncora daquele grupo é descartada (coincidência numérica)
        class _Ext(object):
            run = len(self.runs)
            idx = 0
        checks = list(aliases) + [(_Ext, off) for off in all_ext]
        for _ in range(len(self.runs) + 1):
            bad = None
            for e, off in checks:
                for ri, a in enumerate(out):
                    if a is None or not (a <= off < a + layouts[ri][1]):
                        continue
                    hit = None
                    for rel, kind, tgt in layouts[ri][0]:
                        if a + rel == off:
                            hit = tgt
                            break
                    if hit is None or ri > e.run or (ri == e.run and hit.idx >= e.idx):
                        bad = (ri, a)
                    break
                if bad:
                    break
            if not bad:
                break
            banned.add(bad)
            out = choose(banned)
        self._anchor_cache = (en_reference, list(out))
        return out

    # --- leitura -------------------------------------------------------------------------
    def read_strings(self, en_reference=None):
        """Lista de dicts {key, text, run, alias} na ordem da zone. O texto de entradas-alias é resolvido
        pela âncora do grupo de destino (ou pelo inglês de referência)."""
        anchors = self.anchors(en_reference)
        addr_to_text = {}
        for run, a in zip(self.runs, anchors):
            if a is None:
                continue
            lay, _ = self.run_layout(run)
            for rel, kind, e in lay:
                addr_to_text[a + rel] = e.text if kind == "v" else e.key
        out = []
        for e in self.entries():
            src = None
            if e.text is not None:
                txt = e.text
            elif e.vptr == 0:
                txt = b""
            else:
                txt = addr_to_text.get(alias_offset(e.vptr))
                src = "anchor" if txt is not None else None
                if txt is None and en_reference is not None and e.key_str in en_reference:
                    txt = en_reference[e.key_str].encode(TEXT_ENCODING, "replace")
                    src = "ref"
                if txt is None:
                    txt = b""
            out.append({"key": e.key_str, "text": txt.decode(TEXT_ENCODING, "replace"),
                        "run": e.run, "alias": e.text is None and e.vptr != 0, "alias_src": src,
                        "key_alias": e.key is None, "key_resolved": e.key_resolved})
        return out

    def _parse_table_cells(self, pos, cells_pos, cols, rows, name):
        """Células de uma stringtable a partir de cells_pos. Exige que TODAS sejam -1, 0 ou ponteiro válido e que
        as strings em linha sejam texto: assim um trecho qualquer de dados não passa por tabela."""
        z = self.data
        n = cols * rows
        if n < 2 or cells_pos + 8 * n > self.assets_end:
            return None
        raw = struct.unpack_from(">%dI" % (2 * n), z, cells_pos)
        ptrs = list(raw[0::2])
        for x in ptrs:
            if not (x in (0, PTR_INLINE) or is_any_alias(x)):
                return None
            if x not in (0, PTR_INLINE):
                b = (x - 1) >> BLOCK_SHIFT
                if ((x - 1) & OFFSET_MASK) >= self.blocks[b]:
                    return None
        q = cells_pos + 8 * n
        mem = ((len(name) + 1 + 3) & ~3) if name else 0
        mem += 8 * n
        inline = {}
        for ci, x in enumerate(ptrs):
            if x == PTR_INLINE:
                e = z.find(b"\0", q, min(self.assets_end, q + 65536))
                if e < 0 or _TEXT_BAD.search(z[q:e]):
                    return None
                inline[ci] = (q, z[q:e], mem)
                mem += e + 1 - q
                q = e + 1
        return {"pos": pos, "name": name, "cells_pos": cells_pos, "cols": cols, "rows": rows, "ptrs": ptrs,
                "inline": inline, "end": q}

    def _parse_table_at(self, name_pos, name_end):
        """Stringtable cujo nome em linha começa em name_pos (o NUL do nome fica em name_end). No IW4 a struct é
        {char* name; int columnCount; int rowCount; StringTableCell* values} e cada célula {char* string; int hash}
        (8 bytes): o array de células vem logo depois do nome e as strings em linha vêm depois dele, na ordem."""
        z = self.data
        if name_pos < 16:
            return None
        nptr, cols, rows, vptr = struct.unpack_from(">IIII", z, name_pos - 16)
        if nptr != PTR_INLINE or vptr != PTR_INLINE or not (0 < cols < 64 and 0 < rows < 100000):
            return None
        name = z[name_pos:name_end]
        if not name or any(c < 32 or c > 126 for c in name):
            return None
        return self._parse_table_cells(name_pos - 16, name_end + 1, cols, rows, name.decode("ascii"))

    _ALIAS_NAMED_TABLE_RE = re.compile(
        rb"(?=[\x01-\x7f][\s\S]{3}\x00\x00\x00[\x01-\x3f]\x00[\x00-\x01][\s\S]{2}\xff\xff\xff\xff)")

    def _parse_stringtables(self):
        """Todas as stringtables da zone: com nome em linha (*.csv) e com o nome por ponteiro (o nome já tinha sido
        carregado antes): {alias}{colunas}{linhas}{-1} com as células logo em seguida. As células delas podem apontar
        para textos e chaves dos grupos de localize (legendas de vídeo, frases de morte, Special Ops...): o motor
        as redireciona na reinjeção."""
        z = self.data
        out = []
        if ASSET_STRINGTABLE not in self.types:
            return out
        for m in self._ALIAS_NAMED_TABLE_RE.finditer(z, self.assets_start, self.assets_end):
            p = m.start()
            nptr, cols, rows = struct.unpack_from(">III", z, p)
            if not is_any_alias(nptr) or not (0 < cols < 64 and 0 < rows < 100000):
                continue
            t = self._parse_table_cells(p, p + 16, cols, rows, "")
            if t:
                t["name"] = "(tabela em 0x%X)" % p
                out.append(t)
        pos = self.assets_start
        while True:
            i = z.find(b".csv\0", pos, self.assets_end)
            if i < 0:
                break
            pos = i + 1
            name_end = i + 4
            for s0 in range(name_end - 1, max(self.assets_start + 16, name_end - 160), -1):
                if z[s0 - 4:s0] == b"\xff\xff\xff\xff" and z[s0 - 16:s0 - 12] == b"\xff\xff\xff\xff":
                    t = self._parse_table_at(s0, name_end)
                    if t:
                        out.append(t)
                        pos = t["end"]
                    break
                if z[s0 - 1] == 0:
                    break
        out.sort(key=lambda t: t["pos"])
        return out

    def table_aliases(self):
        """[(índice da célula, endereço)] das células da tabela de legendas que são alias para o bloco 3."""
        t = self.sub_table
        if not t:
            return []
        return [(ci, alias_offset(x)) for ci, x in enumerate(t["ptrs"]) if is_alias(x)]

    def table_cells(self):
        """[(tabela, índice da célula, endereço)] das células alias (bloco 3) de todas as stringtables."""
        out = []
        for t in self.tables:
            for ci, x in enumerate(t["ptrs"]):
                if is_alias(x):
                    out.append((t, ci, alias_offset(x)))
        return out

    def address_map(self, anchors=None):
        """{endereço no bloco 3: (grupo, índice, 'v'|'k', bytes)} das strings dos grupos ancorados."""
        if anchors is None:
            anchors = self.anchors()
        out = {}
        for ri, (run, a) in enumerate(zip(self.runs, anchors)):
            if a is None:
                continue
            lay, _ = self.run_layout(run)
            for rel, kind, e in lay:
                out[a + rel] = (ri, e.idx, kind, e.text if kind == "v" else e.key)
        return out

    def read_video_subtitles_table(self, name=SUBTITLE_TABLE, en_reference=None):
        """Linhas (listas de células, texto) da tabela de legendas de vídeo, ou None se não existir nesta zone.
        Células alias são resolvidas pelos textos dos grupos ancorados ou pelas outras células da tabela."""
        t = self.sub_table if name == SUBTITLE_TABLE else next((x for x in self.tables if x["name"] == name), None)
        if not t:
            return None
        amap = self.address_map(self.anchors(en_reference))
        inline = t["inline"]
        cells_rel = {mem: txt for _q, txt, mem in inline.values()}
        best = None
        internal = [alias_offset(x) for x in t["ptrs"] if is_alias(x) and alias_offset(x) not in amap]
        if internal and cells_rel:
            counts = {}
            for off in internal[:200]:
                for rel in cells_rel:
                    counts[off - rel] = counts.get(off - rel, 0) + 1
            a, c = max(counts.items(), key=lambda kv: kv[1])
            if c >= 2:
                best = a
        out_rows = []
        cols = t["cols"]
        for r in range(t["rows"]):
            row = []
            for c in range(cols):
                ci = r * cols + c
                x = t["ptrs"][ci]
                if ci in inline:
                    txt = inline[ci][1]
                elif x == 0 or not is_alias(x):
                    txt = b""
                else:
                    off = alias_offset(x)
                    hit = amap.get(off)
                    if hit is not None:
                        txt = hit[3]
                    elif best is not None:
                        txt = cells_rel.get(off - best, b"")
                    else:
                        txt = b""
                row.append(txt.decode(TEXT_ENCODING, "replace"))
            out_rows.append(row)
        return out_rows

    # --- referências externas (strings que outros assets apontam) ---------------------
    def pinned_addresses(self, anchors):
        """Endereços (bloco 3) de strings dos grupos que algum dado posterior ao grupo aponta: elas não podem
        mudar de lugar nem de conteúdo. Só dá para saber nos grupos com âncora conhecida."""
        z = self.data
        pinned = set()
        own_ptr_pos = {e.pos for e in self.entries() if is_alias(e.vptr)}
        # células de stringtables são redirecionadas na reinjeção: não fixam strings
        own_ptr_pos.update(t["cells_pos"] + 8 * ci for t, ci, _off in self.table_cells())
        for run, a in zip(self.runs, anchors):
            if a is None:
                continue
            lay, size = self.run_layout(run)
            targets = {struct.pack(">I", make_alias(a + rel)) for rel, kind, e in lay}
            prefixes = sorted({t[:2] for t in targets})
            pat = re.compile(b"(?=(?:" + b"|".join(re.escape(x) for x in prefixes) + b"))")
            start = run[-1].end
            hits = {}
            for m in pat.finditer(z, start, self.assets_end - 3):
                p = m.start()
                if p in own_ptr_pos or z[p:p + 4] not in targets:
                    continue
                n = self._struct_neighbors(p)
                if n >= 2:
                    hits.setdefault(alias_offset(_u32(z, p)), []).append(n)
            # referência de verdade: aparece mais de uma vez, ou uma vez no meio de uma struct bem reconhecível.
            # Uma única ocorrência com vizinhança duvidosa é coincidência em som/textura/navegação.
            pinned.update(a for a, ns in hits.items() if len(ns) >= 2 or max(ns) >= 3)
        return pinned

    def _plausible_word(self, w):
        """Valor que costuma aparecer ao lado de um ponteiro numa struct do jogo: -1/-2/0, inteiro pequeno, outro
        ponteiro válido (bloco e deslocamento dentro do tamanho do bloco) ou float 'redondo' (1.0, 0.5, 146.0...)."""
        if w in (0, PTR_INLINE, PTR_INSERT) or w < 0x10000:
            return True
        b = (w - 1) >> BLOCK_SHIFT
        if b < NUM_BLOCKS and ((w - 1) & OFFSET_MASK) < self.blocks[b]:
            return True
        a = w & 0x7FFFFFFF
        return (w & 0xFFFF) == 0 and 0x3C000000 <= a <= 0x47800000

    def _struct_neighbors(self, p):
        """O mesmo valor de 4 bytes aparece por acaso em dados binários (texturas, sons, compressão). Um ponteiro
        de verdade fica no meio de outros campos de struct: conta os vizinhos plausíveis entre os 4 mais próximos."""
        z = self.data
        n = 0
        for d in (-8, -4, 4, 8):
            q = p + d
            if self.assets_start <= q and q + 4 <= self.assets_end and self._plausible_word(_u32(z, q)):
                n += 1
        return n


# =====================================================================================
# Reinjeção
# =====================================================================================
def _subset_exact(sizes, target):
    """Escolhe índices cuja soma é 'target' (ou o menor valor >= target alcançável). Devolve (índices, soma)."""
    if target <= 0:
        return [], 0
    total = sum(sizes)
    if total < target:
        return list(range(len(sizes))), total
    limit = min(total, target + 4096)
    mask = (1 << (limit + 1)) - 1
    reach = 1
    hist = []
    for s in sizes:
        hist.append(reach)
        reach = (reach | (reach << s)) & mask
    best = None
    for t in range(target, limit + 1):
        if (reach >> t) & 1:
            best = t
            break
    if best is None:
        return list(range(len(sizes))), total
    chosen = []
    t = best
    for i in range(len(sizes) - 1, -1, -1):
        if t == 0:
            break
        prev = hist[i]
        if (prev >> t) & 1:
            continue  # alcançável sem este item
        chosen.append(i)
        t -= sizes[i]
    if t != 0:
        return list(range(len(sizes))), total
    return chosen, best


def _pad_text(raw, n):
    """Acrescenta n bytes invisíveis no fim (pares '^7' e, se ímpar, um espaço)."""
    return raw + b"^7" * (n // 2) + (b" " if n % 2 else b"")


def _serialize_entry(e, vptr, text):
    """Bytes de uma entrada localize: [valor][chave] + texto em linha (se houver) + chave em linha (se houver)."""
    kptr = PTR_INLINE if e.key is not None else e.kptr
    out = struct.pack(">II", vptr, kptr)
    if text is not None:
        out += text + b"\0"
    if e.key is not None:
        out += e.key + b"\0"
    return out


def encode_game_text(text):
    return text.encode(TEXT_ENCODING, "replace")


def rebuild_zone(zone, translations, en_reference=None, log=None):
    """Gera os bytes da zone com as traduções aplicadas.

    translations: {chave: texto final (já com \\n reais)}. Chaves ausentes mantêm o inglês.
    Devolve (bytes_da_zone, relatório)."""
    z = zone.data
    anchors = zone.anchors(en_reference)
    pinned = zone.pinned_addresses(anchors)
    strings = zone.read_strings(en_reference)
    text_of = {}
    unknown_alias = set()        # (run, idx) de aliases cujo texto não deu para descobrir: mantêm o ponteiro
    i = 0
    for run in zone.runs:
        for e in run:
            text_of[(e.run, e.idx)] = strings[i]["text"]
            if strings[i]["alias"] and strings[i]["alias_src"] is None:
                unknown_alias.add((e.run, e.idx))
            i += 1

    def run_changes(run):
        for e in run:
            tr = translations.get(e.key_str)
            if tr is not None and encode_game_text(tr) != encode_game_text(text_of[(e.run, e.idx)]):
                return True
        return False

    changed = {ri for ri, run in enumerate(zone.runs) if run_changes(run)}
    if changed:
        # grupos com aliases de texto conhecido também são reescritos: o alias pode apontar para uma string de
        # um grupo que mudou de layout (o alias passa a apontar para uma cópia no espaço extra ou vira texto)
        for ri, run in enumerate(zone.runs):
            if any(is_alias(e.vptr) and (e.run, e.idx) not in unknown_alias for e in run):
                changed.add(ri)

    rf = zone.final_rawfile
    tail_base = zone.blocks[VIRTUAL]          # primeiro byte livre depois do buffer original
    tail = bytearray()
    tail_index = {}

    def tail_addr(raw):
        if raw not in tail_index:
            tail_index[raw] = tail_base + len(tail)
            tail.extend(raw + b"\0")
        return tail_index[raw]

    report = {"translated": 0, "inline": 0, "tail": 0, "kept_en": 0, "pinned_kept": 0, "padding": 0,
              "runs": len(zone.runs), "anchored_runs": sum(1 for a in anchors if a is not None)}

    new_runs = []   # (start, end, bytes)
    moved = {}      # endereço antigo -> endereço novo (strings dos grupos ancorados reescritos)
    report["unknown_alias"] = len(unknown_alias)
    for ri, (run, anchor) in enumerate(zip(zone.runs, anchors)):
        if ri not in changed:
            report["kept_en"] += len(run)
            continue
        lay, _ = zone.run_layout(run)
        pinned_here = set()
        if anchor is not None:
            for rel, kind, e in lay:
                if anchor + rel in pinned:
                    pinned_here.add((e.idx, kind))

        want = []
        for e in run:
            key = e.key_str
            orig = encode_game_text(text_of[(e.run, e.idx)])
            if (e.idx, "v") in pinned_here:
                want.append(("pin", e.text))
                report["pinned_kept"] += 1
                report.setdefault("kept_keys", []).append(key)
                continue
            if key in translations and translations[key] is not None:
                raw = encode_game_text(translations[key])
                report["translated"] += 1
            elif (e.run, e.idx) in unknown_alias:
                want.append(("keep", None))
                report["kept_en"] += 1
                continue
            else:
                raw = orig
                report["kept_en"] += 1
            if e.text is None and e.vptr == 0 and raw == b"":
                want.append(("null", None))
            else:
                want.append(("txt", raw))

        seg_bounds = []
        cur = []
        for e, w in zip(run, want):
            if w[0] == "pin":
                seg_bounds.append(cur)
                seg_bounds.append([("PINV", e)])
                cur = []
            else:
                cur.append(e)
            if (e.idx, "k") in pinned_here:
                seg_bounds.append(cur)
                seg_bounds.append([("PINK", e)])
                cur = []
        seg_bounds.append(cur)

        decision = {}
        for seg in seg_bounds:
            if seg and isinstance(seg[0], tuple):
                continue
            budget = sum(len(e.text) + 1 for e in seg if e.text is not None)
            cand = []
            for e in seg:
                kind, raw = want[e.idx]
                if kind == "null":
                    decision[e.idx] = ("null",)
                elif kind == "keep":
                    decision[e.idx] = ("keep",)
                else:
                    cand.append((e, raw))
            sizes = [len(raw) + 1 for e, raw in cand]
            total = sum(sizes)
            if total <= budget:
                inline_set = set(range(len(cand)))
                slack = budget - total
            else:
                need = total - budget
                order = sorted(range(len(cand)), key=lambda j: -sizes[j])
                chosen, got = _subset_exact([sizes[j] for j in order], need)
                removed = {order[j] for j in chosen}
                inline_set = set(range(len(cand))) - removed
                slack = got - need
            if slack and not inline_set:
                for e in seg:
                    if e.idx in decision:
                        continue
                    if e.text is not None:
                        decision[e.idx] = ("inline", e.text)
                    elif e.vptr == 0:
                        decision[e.idx] = ("null",)
                    elif (e.run, e.idx) in unknown_alias:
                        decision[e.idx] = ("keep",)
                    else:
                        decision[e.idx] = ("alias", tail_addr(encode_game_text(text_of[(e.run, e.idx)])))
                    report["kept_en"] += 1
                    report["no_room"] = report.get("no_room", 0) + 1
                    report.setdefault("kept_keys", []).append(e.key_str)
                continue
            if slack:
                j = max(inline_set, key=lambda j: sizes[j])
                e, raw = cand[j]
                cand[j] = (e, _pad_text(raw, slack))
                report["padding"] += slack
            for j, (e, raw) in enumerate(cand):
                if j in inline_set:
                    decision[e.idx] = ("inline", raw)
                    report["inline"] += 1
                else:
                    decision[e.idx] = ("alias", tail_addr(raw))
                    report["tail"] += 1

        out = bytearray()
        old_rel = {(e.idx, kind): rel for rel, kind, e in lay}
        mem = 0
        for e in run:
            kind, raw = want[e.idx]
            if kind == "pin":
                d = ("inline", e.text)
            else:
                d = decision[e.idx]
            if anchor is not None:
                if (e.idx, "v") in old_rel:
                    if d[0] == "inline":
                        moved[anchor + old_rel[(e.idx, "v")]] = anchor + mem
                    elif d[0] == "alias":
                        moved[anchor + old_rel[(e.idx, "v")]] = d[1]
                if d[0] == "inline":
                    mem += len(d[1]) + 1
                if (e.idx, "k") in old_rel:
                    moved[anchor + old_rel[(e.idx, "k")]] = anchor + mem
                    mem += len(e.key) + 1
            if kind == "pin":
                out += _serialize_entry(e, PTR_INLINE, e.text)
                continue
            if d[0] == "inline":
                out += _serialize_entry(e, PTR_INLINE, d[1])
            elif d[0] == "alias":
                out += _serialize_entry(e, make_alias(d[1]), None)
            elif d[0] == "keep":
                out += _serialize_entry(e, e.vptr, None)
            else:
                out += _serialize_entry(e, 0, None)
        new_runs.append((run[0].pos, run[-1].end, bytes(out)))

    # --- monta o stream novo -----------------------------------------------------------
    pieces = []
    cursor = 0
    for start, end, blob in new_runs:
        pieces.append(z[cursor:start])
        pieces.append(blob)
        cursor = end

    tail_bytes = bytes(tail)
    if tail_bytes:
        grow = len(tail_bytes)
        # mantém o fim do bloco dos textos múltiplo de 16
        extra = (-grow) % 16
        grow += extra
        tail_bytes += b"\0" * extra
        if tail_base + grow > OFFSET_MASK:
            raise XboxFastFileError("O texto extra passaria do limite de endereços do bloco de textos.")
        new_len = rf["len"] + grow
        # struct do rawfile: [nome][compressedLen][len][buffer]; só o 'len' muda
        pieces.append(z[cursor:rf["pos"] + 8])
        pieces.append(struct.pack(">I", new_len))
        pieces.append(z[rf["pos"] + 12:zone.assets_end])
        pieces.append(tail_bytes)
        cursor = zone.assets_end
    else:
        grow = 0
    pieces.append(z[cursor:])
    new = bytearray(b"".join(pieces))

    delta = len(new) - len(z)
    # células de stringtables (legendas, frases de morte...) que apontavam para strings que mudaram de lugar
    report["table_redirected"] = 0
    if moved:
        for t, ci, off in zone.table_cells():
            if off in moved and moved[off] != off:
                shift = sum(len(b) - (e - s) for s, e, b in new_runs if s < t["pos"])
                if shift:
                    raise XboxFastFileError("Os grupos de texto mudaram de tamanho no stream antes da tabela '%s'."
                                           % t["name"])
                struct.pack_into(">I", new, t["cells_pos"] + 8 * ci, make_alias(moved[off]))
                report["table_redirected"] += 1
    struct.pack_into(">I", new, 0, zone.size + delta)
    struct.pack_into(">I", new, 8 + 4 * VIRTUAL, zone.blocks[VIRTUAL] + grow)
    stream_len = zone.stream_end + delta
    new = bytes(new[:stream_len])
    report["tail_bytes"] = len(tail)
    report["virtual_growth"] = grow
    report["stream_delta"] = delta
    report["first_change"] = new_runs[0][0] if new_runs else None
    return new, report


# =====================================================================================
# Verificação
# =====================================================================================
def verify_rebuilt(orig_zone, new_bytes, translations, en_reference=None):
    """Reabre a zone gerada e confere: mesma quantidade de assets/grupos, cada chave com o texto esperado,
    e o mesmo total de bytes de strings em cada grupo (as posições do resto do bloco 3 não mudam).
    Devolve lista de problemas (vazia = OK)."""
    problems = []
    nz = Zone(new_bytes)
    orig_list = list(orig_zone.entries())
    new_list = list(nz.entries())
    if len(orig_list) != len(new_list):
        problems.append("quantidade de textos mudou")
        return problems
    for a, b in zip(orig_list, new_list):
        if b.key is None and b.kptr == a.kptr:
            b.rkey = a.rkey
        if a.key_str != b.key_str:
            problems.append("chave mudou: %s != %s" % (a.key_str, b.key_str))
            return problems
    if nz.types != orig_zone.types:
        problems.append("lista de assets mudou")
    if len(nz.runs) != len(orig_zone.runs):
        problems.append("quantidade de grupos de texto mudou")
        return problems
    for a, b in zip(orig_zone.runs, nz.runs):
        if Zone.run_layout(a)[1] != Zone.run_layout(b)[1]:
            problems.append("grupo em 0x%X mudou de tamanho no bloco de textos" % a[0].pos)
        if a[0].pos != b[0].pos:
            problems.append("grupo em 0x%X mudou de posição no stream" % a[0].pos)
    for i in range(NUM_BLOCKS):
        if i != VIRTUAL and nz.blocks[i] != orig_zone.blocks[i]:
            problems.append("bloco %d mudou de tamanho" % i)
    # tudo fora dos grupos de texto e do rawfile final continua idêntico
    o = orig_zone.data
    if o[4:8 + 4 * VIRTUAL] != new_bytes[4:8 + 4 * VIRTUAL] or o[12 + 4 * VIRTUAL:HEADER_SIZE] != \
            new_bytes[12 + 4 * VIRTUAL:HEADER_SIZE]:
        problems.append("cabeçalho da zone mudou além do tamanho")
    cur = HEADER_SIZE       # o cabeçalho muda de propósito (size e bloco 3)
    for ra, rb in zip(orig_zone.runs, nz.runs):
        if o[cur:ra[0].pos] != new_bytes[cur:rb[0].pos]:
            problems.append("dados entre grupos de texto mudaram (antes de 0x%X)" % ra[0].pos)
            break
        cur = ra[-1].end
    rf_o, rf_n = orig_zone.final_rawfile, nz.final_rawfile
    if rf_o["pos"] != rf_n["pos"]:
        problems.append("rawfile final mudou de posição")
    else:
        seg_o = bytearray(o[cur:rf_o["pos"] + 8])
        seg_n = bytearray(new_bytes[cur:rf_n["pos"] + 8])
        if seg_o != seg_n and orig_zone.tables:
            # as células das stringtables são redirecionadas de propósito (conferidas à parte)
            for t, ci, _off in orig_zone.table_cells():
                p = t["cells_pos"] + 8 * ci - cur
                if 0 <= p and p + 4 <= len(seg_o):
                    seg_o[p:p + 4] = b"\0\0\0\0"
                    seg_n[p:p + 4] = b"\0\0\0\0"
        if seg_o != seg_n:
            problems.append("dados depois dos textos mudaram")
    tail_base = orig_zone.blocks[VIRTUAL]
    buf = new_bytes[rf_n["buf"]:rf_n["buf"] + rf_n["len"] + 1]
    orig_len = rf_o["len"] + 1
    if buf[:orig_len] != o[rf_o["buf"]:rf_o["buf"] + orig_len]:
        problems.append("conteúdo original do rawfile final mudou")
    tail = buf[orig_len:]
    old_strings = {s["key"]: s["text"] for s in orig_zone.read_strings(en_reference)}
    for e in nz.entries():
        key = e.key_str
        if e.text is not None:
            got = e.text
        elif e.vptr == 0:
            got = b""
        else:
            off = alias_offset(e.vptr)
            if off >= tail_base:
                rel = off - tail_base
                end = tail.find(b"\0", rel)
                if end < 0:
                    problems.append("alias fora do espaço extra em %s" % key)
                    continue
                got = tail[rel:end]
            else:
                got = None   # alias antigo ainda apontando para string fixa
        if got is None:
            continue
        exp = translations.get(key)
        exp_raw = encode_game_text(exp) if exp is not None else encode_game_text(old_strings.get(key, ""))
        g = got
        if g != exp_raw and g.startswith(exp_raw):
            pad = g[len(exp_raw):]
            if pad.endswith(b" "):
                pad = pad[:-1]
            if pad == b"^7" * (len(pad) // 2):
                g = exp_raw
        if g != exp_raw:
            problems.append("texto errado em %s: %r != %r" % (key, got[:80], exp_raw[:80]))
    return problems


def verify_tables(orig_zone, new_bytes, translations, en_reference=None):
    """Confere as células das stringtables: as que apontavam para um texto de localize apontam agora para o texto
    esperado (tradução, ou o inglês original); as que apontavam para uma chave, para a mesma chave; as demais não
    mudaram. Devolve lista de problemas."""
    if not orig_zone.tables:
        return []
    problems = []
    nz = Zone(new_bytes)
    anchors = orig_zone.anchors(en_reference)
    old_map = orig_zone.address_map(anchors)
    new_map = {}
    for ri, (run, a) in enumerate(zip(nz.runs, anchors)):
        if a is None:
            continue
        lay, _ = Zone.run_layout(run)
        for rel, kind, e in lay:
            new_map[a + rel] = e.text if kind == "v" else e.key
    tail_base = orig_zone.blocks[VIRTUAL]
    rf = nz.final_rawfile
    buf = new_bytes[rf["buf"]:rf["buf"] + rf["len"] + 1]
    tail = buf[orig_zone.final_rawfile["len"] + 1:]
    keys = [[e.key_str for e in run] for run in orig_zone.runs]
    old_texts = {s["key"]: s["text"] for s in orig_zone.read_strings(en_reference)}
    new_tables = {t["pos"]: t for t in nz.tables}
    for t in orig_zone.tables:
        nt = new_tables.get(t["pos"])
        if not nt or len(nt["ptrs"]) != len(t["ptrs"]):
            problems.append("tabela '%s' mudou de formato" % t["name"])
            continue
        for ci, x0 in enumerate(t["ptrs"]):
            x = nt["ptrs"][ci]
            hit = old_map.get(alias_offset(x0)) if is_alias(x0) else None
            if hit is None:
                if x != x0:
                    problems.append("célula %d da tabela '%s' mudou sem motivo" % (ci, t["name"]))
                continue
            if not is_alias(x):
                problems.append("célula %d da tabela '%s' deixou de ser alias" % (ci, t["name"]))
                continue
            noff = alias_offset(x)
            if noff >= tail_base:
                rel = noff - tail_base
                end = tail.find(b"\0", rel)
                got = tail[rel:end] if end >= 0 else None
            else:
                got = new_map.get(noff)
            if hit[2] == "k":
                exp_raw = hit[3]
            else:
                key = keys[hit[0]][hit[1]]
                exp = translations.get(key)
                exp_raw = encode_game_text(exp) if exp is not None else encode_game_text(old_texts.get(key, ""))
            if got is None:
                problems.append("célula %d da tabela '%s' aponta para lugar desconhecido" % (ci, t["name"]))
                continue
            if got != exp_raw and got.startswith(exp_raw):
                pad = got[len(exp_raw):]
                if pad.endswith(b" "):
                    pad = pad[:-1]
                if pad == b"^7" * (len(pad) // 2):
                    got = exp_raw
            if got != exp_raw:
                problems.append("texto errado na célula %d da tabela '%s': %r != %r"
                                % (ci, t["name"], got[:60], exp_raw[:60]))
    return problems


def sha1_bytes(data):
    return hashlib.sha1(data).hexdigest()


def patch_ff_bytes(ff_bytes, translations, en_reference=None, log=None, level=ZLIB_LEVEL):
    """Aplica as traduções num .ff do MW2 de Xbox 360 inteiro (bytes). Devolve (novo_ff_bytes, relatório)."""
    hdr, zone_data = decompress_ff_bytes(ff_bytes)
    zone = Zone(zone_data)
    new_zone, report = rebuild_zone(zone, translations, en_reference)
    kept = set(report.get("kept_keys", []))
    effective = {k: v for k, v in translations.items() if k not in kept}
    problems = verify_rebuilt(zone, new_zone, effective, en_reference)
    problems += verify_tables(zone, new_zone, effective, en_reference)
    if problems:
        raise XboxFastFileError("Falha na verificação da zone gerada: " + "; ".join(problems[:8]))
    ff = build_ff_bytes(hdr, new_zone, level)
    # confere a descompressão e o cabeçalho do resultado
    hdr2, z2 = decompress_ff_bytes(ff)
    if z2 != new_zone:
        raise XboxFastFileError("Falha na verificação da compressão do .ff gerado.")
    if hdr2.file_size != len(ff) or hdr2.prefix != hdr.prefix:
        raise XboxFastFileError("Falha na verificação do cabeçalho do .ff gerado.")
    report["ff_size"] = len(ff)
    report["orig_ff_size"] = len(ff_bytes)
    return ff, report


def extract_ff_strings(ff_path, en_reference=None):
    """Lê os textos de um .ff do Xbox 360: (lista de {key,text,...}, linhas da video/subtitles.csv ou None)."""
    _, zone_data = decompress_ff(ff_path)
    zone = Zone(zone_data)
    return zone.read_strings(en_reference), zone.read_video_subtitles_table(en_reference=en_reference)


# --- .str (formato StringEd, igual ao exportado pelo OAT no PC) -----------------------
def escape_str_value(text):
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n")


def build_str_text(ff_name, strings):
    lines = [
        '// Dumped from Xbox 360 fastfile "%s" (MW2 Translation Studio Xbox 360).\n' % ff_name,
        'VERSION             "1"\n',
        'CONFIG              "C:/trees/cod3/cod3/bin/StringEd.cfg"\n',
        'FILENOTES           ""\n\n',
    ]
    seen = set()
    for s in strings:
        if s["key"] in seen:
            continue
        seen.add(s["key"])
        lines.append("REFERENCE           %s\n" % s["key"])
        lines.append('LANG_ENGLISH        "%s"\n\n' % escape_str_value(s["text"]))
    lines.append("ENDMARKER\n")
    return "".join(lines)


def str_value_to_game_text(value):
    """Desfaz os escapes do .str (\\n, \\", \\\\) como o jogo faria ao compilar."""
    return re.sub(r'\\(["n\\])', lambda m: {"n": "\n"}.get(m.group(1), m.group(1)), value)
