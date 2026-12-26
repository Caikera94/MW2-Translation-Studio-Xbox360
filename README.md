# MW2 Translation Studio Xbox 360

Ferramenta para traduzir para o português (PT-BR) o **Call of Duty: Modern Warfare 2 (2009) de Xbox 360**
(campanha e Operações Especiais).
Com ela você extrai os textos dos arquivos `.ff` do jogo, traduz (à mão, com DeepL ou com o Google), revisa,
gera os `.ff` traduzidos e monta um **instalador .EXE** para distribuir a tradução.

Ela lê e grava os FastFiles do Xbox 360 (formato `IWffu100`) por conta própria, sem precisar do OpenAssetTools. Os
textos traduzidos são reescritos dentro do `.ff` original sem mudar nenhum outro recurso do jogo.

## Só quer jogar em português?

A tradução **PT-BR pronta** do MW2 de Xbox 360 (instalador `.exe`, campanha e Operações Especiais) está no Release
**[Tradução PT-BR v1.0](../../releases/tag/traducao-v1.0)**. Abra o instalador, escolha a pasta do jogo (a que tem o
`default.xex` e os `.ff`) e clique em **Instalar**.

## Download do Studio

Baixe o **`MW2_Translation_Studio_Xbox360.exe`** na página de
[**Releases**](../../releases/latest). Não precisa instalar nada: coloque o `.exe` numa pasta própria e abra.
Ele cria ao lado dele as pastas de trabalho (`translation\`, `FF_Recompilados\`, `Pacote_Instalador\`, `dist\`).

> Este repositório tem **só o código** do Studio. Nenhum arquivo do jogo, texto original ou banco de traduções vem junto:
> o Studio extrai os textos em inglês dos `.ff` do seu próprio jogo, e o banco de traduções começa vazio.

## O que você precisa

Os **arquivos `.ff` originais (em inglês) do jogo de Xbox 360**, que ficam na pasta do jogo, ao lado do
`default.xex`. Para jogar com os arquivos traduzidos: o emulador **Xenia** ou um Xbox 360 com RGH/JTAG.

Só a campanha e as Operações Especiais são traduzidas: os `.ff` do multiplayer do Xbox 360 são assinados (RSA) e o jogo recusa alterações neles.

## Como usar (resumo)

1. Abra o Studio e, em **Pasta do jogo (Xbox 360)**, escolha a pasta do jogo (a do `default.xex`).
2. **Aba 1:** clique em **☑ Todos** e depois em **Extrair Textos dos .FF Marcados**.
3. Traduza os textos (editor, tradução em lote com DeepL/Google, glossário, Localizar & Substituir).
4. Rode o **🛡️ Sanity Check** e clique em **Compilar Todos os .FF Traduzidos**. Para testar, copie os `.ff` de
   `FF_Recompilados` para a pasta do jogo (guarde os originais antes).
5. **Aba 3:** gere o pacote `.DAT` e compile o **instalador .EXE** para distribuir a tradução. Se houver vídeos traduzidos ao lado do Studio
   (`legal.bik`, o aviso legal, e `intro_credits_load.bik`, a abertura da campanha), eles entram no pacote, e o instalador
   guarda e restaura os originais.

Vai aproveitar uma tradução feita para o PS3? O botão **Adaptar Traduções do PS3 ao Xbox 360** troca os botões e termos
(R1 → RT, Quadrado → X, PSN → Xbox LIVE...).

O manual completo, com a função de cada botão, fica no **[LEIA-ME.md](LEIA-ME.md)**.

## Rodar a partir do código

Requer **Python 3** (com Tkinter, que já vem no instalador oficial do Windows).

```bat
python "MW2 TRANSLATION STUDIO XBOX 360.py"
```

Opcionais: `pip install deep-translator pillow` (tradução pelo Google e pré-visualização de imagens).

Para gerar o `.exe`, rode o **`Compilar Studio EXE.bat`**. Ele instala o PyInstaller se faltar e cria o
`.exe` na pasta do projeto. Se houver um `mw2.ico` na pasta, ele vira o ícone.

Testes do motor dos FastFiles:

```bat
set XBOX_FF_DIR=C:\caminho\para\o\jogo
python -m unittest discover -s tests -v
```

## Estrutura

| Arquivo | Responsável por |
|---|---|
| `MW2 TRANSLATION STUDIO XBOX 360.py` | Ponto de entrada (monta a janela). |
| `xbox_fastfile.py` | Leitura e gravação dos `.ff` do Xbox 360: descompressão, textos (localize) e reinjeção. |
| `studio_build.py` | Extrair, compilar, vídeos, relatório de espaço e pacote `.DAT` do instalador. |
| `studio_ui.py` | Interface. |
| `studio_strings.py` | Aba 1: lista de `.ff`, tabela de textos, editor e tradução em lote. |
| `studio_csv.py` | Aba 2: legendas dos vídeos (`VIDSUBTITLES_*`). |
| `studio_installer.py`, `installer_template.py` | Aba 3 e o instalador standalone. |
| `studio_translate.py` | Motores DeepL e Google, com proteção dos códigos do jogo. |
| `studio_tools.py` | Glossário, Sanity Check, Localizar/Substituir, desfazer, relatório. |
| `studio_port.py`, `mwr_fastfile.py` | Porte da tradução do *Modern Warfare 2 Campaign Remastered*. |
| `studio_meta.py`, `studio_persistence.py`, `studio_common.py` | Metadados, configuração, backups e utilitários. |
| `mw2_dicionario.py`, `mw2_correcoes.py` | Glossário militar e regras da tradução automática. |

## Créditos

Criado por **Caikera** (Discord: `caikera_`).

### Agradecimento especial: CoD-FF-Tools

A leitura e a gravação dos FastFiles só foram possíveis graças ao
**[CoD-FF-Tools](https://github.com/primetime43/CoD-FF-Tools)**, de **[primetime43](https://github.com/primetime43)**.
O código-fonte dele foi a nossa referência para entender o formato dos `.ff` de Call of Duty nos consoles: o cabeçalho
`IWffu100`, a compressão, a lista de assets e a estrutura das entradas de texto (*localize*).
Foi com esse conhecimento que o Studio passou a extrair os textos dos `.ff` e a compilá-los de volta.

O motor do Studio (`xbox_fastfile.py`) é uma implementação própria em Python, escrita do zero. Nenhum código do
CoD-FF-Tools foi copiado, e ele é distribuído sob a licença dele (GPL-3.0).

Agradecimentos também a quem o primetime43 credita no projeto dele: **BuC-ShoTz**, **aerosoul94**,
**EliteMossy** e **Fixed Username**.

## Licença

Código distribuído sob a **[licença MIT](LICENSE)**: pode ser usado, copiado, modificado e redistribuído
livremente, desde que o aviso de copyright e a licença sejam mantidos.

*Call of Duty* é marca registrada da Activision. Este é um projeto de fãs, sem vínculo com a Activision ou a
Infinity Ward.
