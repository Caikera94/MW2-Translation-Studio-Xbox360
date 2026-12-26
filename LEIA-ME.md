# MW2 Translation Studio Xbox 360 — Manual de Uso

Programa para traduzir para o português (PT-BR) o **Call of Duty: Modern Warfare 2 de Xbox 360**
(campanha e Special Ops). Com ele você extrai os textos do jogo, traduz (à mão, com DeepL ou com o Google),
revisa, gera os arquivos do jogo já traduzidos e monta um **instalador .EXE** para distribuir a tradução.

O projeto já vem com a tradução feita para a versão de **PS3** (`translation\translated\json`), com os botões e termos
trocados pelos do Xbox 360, e com dois vídeos traduzidos: os avisos legais (`legal.bik`) e a abertura da campanha (`intro_credits_load.bik`).

> Derivado do MW2 Translation Studio PS3. Feito por **Caikera** (Discord: `caikera_`).

> 📌 **Baixou do GitHub?** Lá vai só o programa. O banco de traduções, os textos em inglês, os vídeos traduzidos (`.bik`), o ícone e
> a arte do instalador não vêm junto: o banco começa vazio e os textos saem dos `.ff` do seu jogo (Aba 1, botão 2).
> Onde este manual diz que algo "já vem" traduzido ou extraído, ele fala da pasta completa do projeto.

---

## Sumário

1. [O que vem na pasta](#1-o-que-vem-na-pasta)
2. [Instalação e primeira execução](#2-instalação-e-primeira-execução)
3. [Passo a passo rápido](#3-passo-a-passo-rápido)
4. [O que já vem traduzido do PS3](#4-o-que-já-vem-traduzido-do-ps3)
5. [Barra superior e motor de tradução](#5-barra-superior-e-motor-de-tradução)
6. [Aba 1: Arquivos .FF e Textos](#6-aba-1-arquivos-ff-e-textos)
7. [Aba 2: Legendas de Vídeos](#7-aba-2-legendas-de-vídeos)
8. [Aba 3: Construtor do Instalador](#8-aba-3-construtor-do-instalador)
9. [Ferramentas](#9-ferramentas)
10. [Atalhos de teclado](#10-atalhos-de-teclado)
11. [Códigos especiais do jogo (e os botões do Xbox 360)](#11-códigos-especiais-do-jogo-e-os-botões-do-xbox-360)
12. [Como testar no Xbox 360 / Xenia](#12-como-testar-no-xbox-360--xenia)
13. [Como o programa funciona por dentro](#13-como-o-programa-funciona-por-dentro)
14. [Onde ficam os dados e backups](#14-onde-ficam-os-dados-e-backups)
15. [Problemas comuns](#15-problemas-comuns)

---

## 1. O que vem na pasta

| Item | O que é |
|---|---|
| `MW2 Translation Studio Xbox 360.exe` | O programa já compilado. **Deixe-o nesta pasta**: ele lê os dados que estão ao lado dele. |
| `MW2 TRANSLATION STUDIO XBOX 360.py` | O mesmo programa em código Python (para rodar sem o .exe ou para modificar). |
| `Compilar Studio EXE.bat` | Recompila o `.exe` depois de alterar qualquer arquivo `.py`. |
| `translation\translated\json\` | **O banco de traduções** (veio do projeto do PS3). É o coração do projeto. Faça cópias dele. |
| `translation\exported\` | Os textos em inglês extraídos dos `.ff` do Xbox 360 (gerados pelo programa; já vêm extraídos). |
| `translation\ps3_reference\` | O inglês e o `subtitles.csv` da versão de PS3, usados como referência. Não mexa. |
| `legal.bik` | **Vídeo de avisos legais traduzido.** Substitui o do jogo ao compilar e no instalador. |
| `intro_credits_load.bik` | **Abertura da campanha traduzida**, com as legendas e os letreiros gravados na imagem (o jogo não tem legenda para ela). Vai junto como o `legal.bik`; por causa dela o instalador tem cerca de 190 MB. |
| `translation\backups\` | Backups automáticos do banco (os 10 mais recentes). |
| `FF_Recompilados\` | Onde ficam os `.ff` e os vídeos traduzidos gerados pelo botão **Compilar**. |
| `Pacote_Instalador\` | Onde fica o pacote `mw2_xbox360_ptbr_payload.dat` usado pelo instalador (já vem gerado). |
| `dist\` | Onde aparece o instalador `.EXE` final, pronto para distribuir. |
| `xbox_fastfile.py` | O "motor" que lê e grava os arquivos `.ff` do MW2 de Xbox 360. |
| `mw2_dicionario.py` | Glossário, nomes de personagens e regras da tradução automática. |
| `mw2_correcoes.py` | Regras do DeepL e do Google: textos prontos (patentes, armas, créditos), indicativos de rádio, gíria e acertos pelo inglês da linha. |
| `installer_template.py` | Modelo do instalador (o programa o preenche ao gerar o `.EXE`). |
| `mw2_xbox360_studio_config.json` | Configurações (pastas, chave do DeepL, dados do instalador). |
| `mw2.ico` / `lateral.jpg` | Ícone do programa e do instalador / arte da faixa lateral do instalador. |
| `tests\` | Testes automáticos do motor (`python -m unittest discover -s tests`). |

---

## 2. Instalação e primeira execução

**Para usar o `.exe`:** dê dois cliques em `MW2 Translation Studio Xbox 360.exe`. Não precisa instalar nada.

**Para rodar o `.py`, compilar o `.exe` ou gerar o instalador** você precisa do **Python 3** (marque "Add
Python to PATH"). Os pacotes `pyinstaller`, `pillow` e `deep-translator` são instalados sozinhos pelo `.bat`
ou pela Aba 3, se faltarem.

**Você também precisa do jogo de Xbox 360 extraído**, em inglês e original: a pasta que tem o `default.xex`, os `.ff` e os
`.bik`. O Studio encontra sozinho a pasta `COD MODERN WARFARE 2` ao lado da pasta dele.

> ⚠️ Os `.ff` precisam ser os **originais em inglês**. Se você apontar para arquivos já traduzidos, o
> programa avisa e não extrai, porque o "inglês" extraído seria português.

**Na primeira vez em outro computador:** confira a **Pasta do jogo (Xbox 360)** na barra superior (ou clique em
**🔍 Detectar**), cole a sua chave do DeepL se for usar, e na **Aba 3** confira os caminhos do pacote `.DAT`, do
`lateral.jpg` e do `mw2.ico` (as configurações guardam caminhos completos).

---

## 3. Passo a passo rápido

Os textos já vêm extraídos e traduzidos. Para continuar o trabalho:

1. **Aba 1:** dê dois cliques num `.ff` para abrir os textos dele. Use o filtro **Só não traduzidos** para ver o
   que falta (só os créditos).
2. **Traduza ou revise** no editor. **⚡ Traduzir Visíveis** + **Só não traduzidos** traduz tudo o que falta.
3. **Ctrl+S** salva o banco. Ele também salva sozinho enquanto você trabalha.
4. Abra o **🛡️ Sanity Check**: corrija os erros críticos e revise os avisos **"Inglês do Xbox 360 diferente do PS3"**.
5. **5. 🚀 Compilar Todos os .FF Traduzidos** e **teste no Xenia** (seção 12).
6. **Aba 3:** **🔄 1. Atualizar Pacote .DAT** e depois **🔨 3. Compilar Instalador Único (.EXE)**.

Se um dia você extrair de novo ou trouxer mais traduções do PS3, rode **8. 🎮 Adaptar Traduções do PS3 ao Xbox 360**.

---

## 4. O que já vem traduzido do PS3

O banco é um dicionário `REFERENCE → tradução`. O Xbox 360 usa as mesmas REFERENCES do PS3, então a tradução já feita
para o PS3 serve aqui. Situação dos 46 `.ff` da campanha e do Special Ops que têm textos:

| Grupo | Situação |
|---|---|
| Missões, Special Ops, menus, mensagens do sistema | 100% traduzidos |
| 176 legendas dos vídeos de carregamento | 100% traduzidas |
| `legal.bik` (tela de avisos legais) | vídeo traduzido incluído |
| `intro_credits_load.bik` (abertura da campanha) | vídeo traduzido incluído |
| Créditos (`af_chase`, `ending`, `iw4_credits`) | **em inglês de propósito** (866 textos `CREDIT_*`) |

**Adaptação para o Xbox 360 (já aplicada):** cerca de 90 textos foram reescritos porque citavam coisas do PS3: botões
(R1 → RT, L1 → LT, R2 → RB, L2 → LB, R3 → analógico direito, Quadrado → X...), PlayStation Network → Xbox LIVE,
troféus → conquistas, HDD → dispositivo de armazenamento. Eles têm o campo `xbox_adaptado` no arquivo de metadados e estão
como **não revisados**: vale conferi-los. O botão **8. 🎮 Adaptar Traduções do PS3 ao Xbox 360** repete esse ajuste se
você trouxer mais textos do PS3.

**Ficam em inglês por segurança** (outros recursos do jogo usam a mesma palavra): `EXE_YES`, `EXE_NO`,
`EXE_SV_INFO_NAME`, `SCRIPT_COLON`, `SCRIPT_WAYPOINT_SHEPHERD` e `WEAPON_SMOKEGRENADE` ("Smoke").

**Multiplayer:** os `.ff` do multiplayer do Xbox 360 têm **assinatura digital** e não podem ser alterados. A lista do Studio
mostra só a campanha e o Special Ops, como na versão de PS3.

---

## 5. Barra superior e motor de tradução

| Botão / campo | Função |
|---|---|
| **Pasta do jogo (Xbox 360)** / **Procurar...** / **🔍 Detectar** | Pasta do jogo original (a do `default.xex`). |
| **Lista de vídeos** / **Procurar...** / **▶ Ver** | Os vídeos que substituem os do jogo: escolha na lista `legal.bik` ou `intro_credits_load.bik` para ver ou trocar o arquivo. Os dois vão sempre juntos. Vazio = o da pasta do Studio. Só aceita vídeo Bink (`.bik`). |
| **📏 Espaço** | Simula a gravação de todos os `.ff` e mostra quantos textos cabem no lugar do inglês, quantos vão para o espaço extra e quantos ficam em inglês por segurança. |
| **📂 Abrir 'FF_Recompilados'** / **🛠️ Compilar .FF Selecionado** / **🚀 Compilar Todos** | Gera os `.ff` traduzidos (e copia os vídeos traduzidos). |
| **📦 Exportar Pacote p/ Instalador (.DAT)** | Gera o pacote de traduções que vai dentro do instalador. |
| **📊 Relatório da Campanha** | Progresso por `.ff`: textos traduzidos, palavras, porcentagem. |
| **Provedor / DeepL API Key / Glossário** | DeepL (melhor, precisa de chave; 500 mil caracteres grátis por mês) ou Google (grátis). |

A tradução automática **protege os códigos do jogo** (`^3`, `[{+attack}]`, `&&1`, `\n` e os **ícones de botão do
Xbox 360**), usa as falas vizinhas como contexto e respeita os nomes do glossário. Mesmo assim, **sempre revise**.

---

## 6. Aba 1: Arquivos .FF e Textos

Lista de `.ff` à esquerda, tabela de textos à direita em cima e editor embaixo. Dê **dois cliques** num `.ff` para
abrir os textos dele. O `common` aparece como **⭐ Textos + Legendas** (ele também tem as legendas dos vídeos).

| Botão | Função |
|---|---|
| **☑ Todos / ☐ Limpar / ☑ Marcar Shift** | Marca os arquivos para as ações em lote. |
| **1. 📂 Abrir / Extrair Textos do .FF Selecionado** | Abre os textos (ou lê o `.ff` de novo). |
| **2. 📥 Extrair Textos dos .FF Marcados (Em Lote)** | Extrai os textos dos arquivos marcados (os 49 levam ~1 minuto). |
| **3. 💾 Salvar Traduções no Banco JSON** | O mesmo que Ctrl+S. |
| **4. 🛠️ Compilar Somente Este .FF** / **5. 🚀 Compilar Todos** | Gera os `.ff` traduzidos em `FF_Recompilados`. |
| **6. 📦 Exportar Pacote p/ Instalador (.DAT)** | O mesmo botão da Aba 3. |
| **7. 📥 Portar Tradução Oficial do MW2 Campaign Remastered** | Assistente que traz a tradução oficial do MW2CR (o banco já tem). |
| **8. 🎮 Adaptar Traduções do PS3 ao Xbox 360 (Botões)** | Troca botões e termos do PS3 pelos do Xbox 360 (seção 4). |
| **🛡️ Sanity Check** / **💾 Snapshot (.ZIP)** / **📖 Glossário** | Ferramentas da seção 9. |

**Cores das linhas:** 🟢 oficial MW2CR · 🟠 automática (DeepL/Google) · 🔵 manual · 🟣 revisada · ⚪ sem tradução.
Filtros: arquivo `.str`, busca, **Só não traduzidos**, **⚠️ Erros de Tags** e origem. Traduções oficiais, manuais e
revisadas são **protegidas**: a tradução em lote pergunta antes de sobrescrevê-las.

**⚠️ Erros de Tags** mostra só as linhas traduzidas com problema; ao clicar numa delas, o motivo aparece em
vermelho acima do editor. Confere: **ícone de botão do Xbox 360 faltando** (o "quadradinho" do inglês, ex.: o A em
`Press A to skip`), ícone a mais ou repetido, `&&N`/`%s` faltando ou sobrando (sobrando pode travar o jogo),
`[{comando}]` faltando ou a mais, `[{ }]` aberto, cor `^N` faltando ou malformada, **termo do PS3** (`R1`,
`PSN`, "troféu"...), **nome de tecla/mouse do PC**
(`Left Mouse`, `F1`, `ESC`, "Clique"...), `\n` que o inglês tem e a tradução não (ou `\n` sobrando no fim), barra
`\` ou aspas `"` soltas e caracteres que o jogo mostra como `?`. No editor, os ícones de botão ficam destacados.

No editor: **🔠 MAIÚSCULAS**, **🔤 Primeira Maiúscula**, **Copiar Inglês** (útil para copiar os ícones de botão),
**⚡ Auto-Traduzir**, **✔ Marcar Revisada**, **✅ Salvar Linha e Avançar** (Ctrl+Enter). Para **apagar uma tradução**
e voltar ao inglês, deixe a caixa vazia e avance.

---

## 7. Aba 2: Legendas de Vídeos

São as legendas dos vídeos de carregamento das missões. No MW2 de Xbox 360 elas ficam na tabela `video/subtitles.csv`
do **`common.ff`**, e o texto de cada fala é o texto de uma chave `VIDSUBTITLES_*` do próprio `common`. Esta aba
mostra esses textos na ordem e no tempo em que aparecem em cada vídeo (os tempos vêm do `subtitles.csv` de referência,
porque no Xbox 360 eles ficam guardados em outro lugar da zone).

> Uma legenda traduzida aqui é o mesmo texto da Aba 1 (chave `VIDSUBTITLES_...`), e vice-versa. As 176 legendas
> já vêm traduzidas.

Ao compilar o `common.ff`, o motor grava as falas traduzidas e **redireciona as células da tabela** para os
textos novos (seção 13). Nas legendas, o começo `^2Nome: ^7` é o nome de quem fala; mantenha esse formato.

---

## 8. Aba 3: Construtor do Instalador

Gera o **instalador `.EXE`** que você distribui. Ele leva só as traduções e os vídeos traduzidos (nenhum `.ff` do jogo). O
jogador escolhe a **pasta do jogo** (a do `default.xex`) e o instalador traduz os `.ff` dele e troca os vídeos.

| Botão | Função |
|---|---|
| **🔄 1. Atualizar Pacote .DAT Agora** | Gera o pacote e já **testa a aplicação em cada arquivo** (o arquivo com problema fica de fora). Rode sempre antes de gerar o `.EXE`. |
| **👁️ 2. Testar Instalador na Tela** | Abre o instalador para ver como ficou. |
| **🔨 3. Compilar Instalador Único (.EXE)** | Gera o `.EXE` final na pasta `dist` (cerca de 1 minuto). |

O instalador guarda uma cópia dos `.ff` e dos vídeos originais (subpasta
`_backup_original_mw2_xbox360_ptbr`) e permite **Restaurar Idioma Inglês Original**. Os vídeos originais são sempre guardados, mesmo com
a cópia dos `.ff` desmarcada. Reinstalar sempre parte do original guardado. **Console:** instale na pasta do jogo no PC e
depois copie a pasta para o HD/pendrive do Xbox 360.

---

## 9. Ferramentas

### 9.1 🛡️ Sanity Check

- **🚨 Crítico** (pode travar o jogo ou quebrar o texto): parâmetro `&&1` / `%s` faltando ou sobrando, `[{` sem
  fechar, ícone de botão que o inglês do Xbox 360 não tem.
- **⚠️ Aviso**: **inglês do Xbox 360 diferente do PS3** (a tradução veio do PS3: confira), caractere que o jogo mostra como
  `?`, linha longa demais, texto do MW2CR que pode ser de outro jogo.

**Dois cliques** numa linha abrem o texto no editor.

### 9.2 Outras

- **🔍 Localizar & Substituir (Ctrl+H)**, **📊 Relatório da Campanha**, **📖 Glossário** (termos em `mw2_dicionario.py`).
- **Backups:** o banco é salvo sozinho; os 10 backups mais recentes ficam em `translation\backups`.
  **💾 Snapshot do Projeto (.ZIP)** (Ctrl+Shift+B) cria um `.zip` com o banco inteiro.

---

## 10. Atalhos de teclado

| Atalho | Ação |
|---|---|
| **Ctrl+S** | Salvar o banco de traduções |
| **Ctrl+Enter** | Salvar a linha e ir para a próxima |
| **Alt+↓ / Alt+↑** | Próxima / linha anterior |
| **Ctrl+T** | Auto-traduzir a linha atual |
| **Ctrl+H** | Localizar & Substituir |
| **Ctrl+Shift+Z** | Desfazer a última ação em lote (inclui a adaptação ao Xbox 360) |
| **Ctrl+Shift+B** | Snapshot (.ZIP) do projeto |

---

## 11. Códigos especiais do jogo (e os botões do Xbox 360)

A tradução **precisa manter** estes códigos iguais aos do inglês do Xbox 360. O Studio avisa em vermelho quando falta algum.

| Código | Significado | Exemplo |
|---|---|---|
| `^0` a `^9` | Cor do texto (`^3` amarelo, `^7` branco, `^2` verde...) | `Puxe ^3[{+attack}]^7 para atirar.` |
| `[{+attack}]`, `[{+speed_throw}]`... | Botão do comando (o jogo troca pelo ícone) | `Segure ^3[{+speed_throw}]^7 para golpear.` |
| `&&1`, `&&2` | Valor inserido pelo jogo (número, nome, botão...) | `Inimigos restantes: &&1` |
| `\n` | Quebra de linha | `Linha 1\nLinha 2` |
| **Ícones de botão do Xbox 360** | Caracteres especiais dentro do texto. No Studio aparecem como `⟦U+0001⟧` (A), `⟦U+0002⟧` (B), `⟦U+0003⟧` (X), `⟦U+0004⟧` (Y), `⟦U+0005⟧`/`⟦U+0006⟧` (LB/RB), `⟦U+0012⟧`/`⟦U+0013⟧` (LT/RT)... | `Aperte ⟦U+0001⟧ para selecionar.` |

Para pôr um ícone de botão na tradução, use **Copiar Inglês** e reescreva o texto em volta dele. Não use
**travessão** (—) nem aspas curvas: o Studio troca por hífen e aspas retas ao compilar.

---

## 12. Como testar no Xbox 360 / Xenia

1. Compile com **5. 🚀 Compilar Todos os .FF Traduzidos**. Os vídeos traduzidos vão junto.
2. **Faça uma cópia dos originais** (`.ff`, `legal.bik` e `intro_credits_load.bik`).
3. Copie os arquivos de `FF_Recompilados` por cima dos originais na **pasta do jogo** (a que tem o `default.xex`).
4. **Xenia:** abra o `default.xex`. **Console:** copie a pasta do jogo para o HD/pendrive (precisa ser um console que rode
   jogos extraídos).
5. Confira o vídeo de avisos legais, os menus, as dicas, as legendas e os vídeos de carregamento.
6. Para voltar ao inglês, devolva os originais (ou use o **Restaurar** do instalador).

> **Xenia:** se o jogo acusar caminho inválido, use uma pasta sem acentos no nome (ex.: `D:\Jogos\MW2`).

---

## 13. Como o programa funciona por dentro

**Os arquivos `.ff` do MW2 de Xbox 360** (cabeçalho `IWffu100`, versão `0x10D`) têm um cabeçalho estendido (data, região,
uma tabela de imagens com 12 bytes por entrada, `fileSize` e `maxFileSize`) e depois **um único fluxo zlib** até o fim do
arquivo (no PS3 são blocos de 64 KB). Descomprimido, vira uma "zone" com todos os recursos da fase, entre eles os
**textos** (*localize*: uma chave e um texto).

**Extração:** o Studio descomprime o `.ff`, encontra os grupos de textos e grava os textos em inglês em
`translation\exported\str\<arquivo>\<arquivo>.str` (mesmo formato StringEd). Também resolve:
- textos que são **ponteiros** para outro texto igual (o jogo guarda só uma cópia de cada string);
- entradas cuja **chave** é um ponteiro (ex.: `SENTRY_MOVE`), cujo nome vem do inglês de referência do PS3;
- as **stringtables** (`video/subtitles.csv`, `sp/deathquotetable.csv`, a tabela de Special Ops...), cujas células
  apontam para textos e chaves dos grupos de localize.

**Compilação:** a zone tem muitos ponteiros internos (no IW4: bloco nos 4 bits altos, deslocamento nos 28 de baixo).
Se um texto maior empurrasse o resto do arquivo, o jogo travaria. Por isso o Studio:

1. Mantém cada grupo de textos ocupando **exatamente os mesmos bytes** de antes. Nenhum outro recurso muda de lugar.
2. Coloca **no lugar do inglês** as traduções que cabem e completa a sobra com `^7` (invisível).
3. Manda as traduções **maiores** para um **espaço extra** no buffer do rawfile final da zone (o último dado do
   bloco de textos), sem mover nenhum outro dado.
4. **Redireciona as células das stringtables** (legendas, frases de morte, Special Ops) para os textos novos.
5. Deixa **em inglês** os poucos textos que outros recursos do jogo usam diretamente (o **📏 Espaço** mostra quais).
6. Reabre a zone gerada e **confere chave por chave e célula por célula** antes de gravar; atualiza `fileSize`.

**Módulos do código:**

| Arquivo | Responsável por |
|---|---|
| `MW2 TRANSLATION STUDIO XBOX 360.py` | Ponto de entrada; monta a janela. |
| `xbox_fastfile.py` | Leitura e gravação dos `.ff` do MW2 de Xbox 360 (motor). |
| `studio_build.py` | Extrair, compilar, vídeos traduzidos, adaptar PS3 → Xbox 360, relatório de espaço, pacote `.DAT`. |
| `studio_ui.py` / `studio_strings.py` / `studio_csv.py` | Interface, Aba 1 e Aba 2. |
| `studio_installer.py` + `installer_template.py` | Aba 3 e o instalador. |
| `studio_translate.py` | DeepL e Google, proteção dos códigos do jogo. |
| `studio_tools.py` | Glossário, Sanity Check, Localizar/Substituir, desfazer, relatório. |
| `studio_port.py` + `mwr_fastfile.py` | Porte da tradução oficial do MW2 Campaign Remastered. |
| `studio_meta.py` / `studio_persistence.py` | Origem/revisão das traduções; configurações, salvamento e backups. |
| `studio_common.py` | Constantes do jogo, utilitários e a regra de adaptação PS3 → Xbox 360. |

Depois de alterar qualquer `.py`, rode o **`Compilar Studio EXE.bat`**.

---

## 14. Onde ficam os dados e backups

| O quê | Onde |
|---|---|
| Traduções (o principal) | `translation\translated\json\all_strings_ptbr.json` |
| Origem / revisão / adaptação de cada linha | `translation\translated\json\all_strings_meta.json` (campo `xbox_adaptado`) |
| Legendas de vídeo | `translation\translated\json\video_subtitles_ptbr.json` |
| Inglês de referência do PS3 | `translation\ps3_reference\` |
| Backups automáticos | `translation\backups\` |
| Configurações e chave do DeepL | `mw2_xbox360_studio_config.json` |
| Log de erros do programa | `studio_crash_report.log` |

> **Ao passar o projeto para outra pessoa,** apague a chave do DeepL do `mw2_xbox360_studio_config.json`.

---

## 15. Problemas comuns

| Problema | Solução |
|---|---|
| A lista de `.ff` está vazia | Confira a **Pasta do jogo** e clique em **🔄 Atualizar Lista .FF**. |
| "Não é seguro extrair: a tradução está instalada" | A pasta tem `.ff` já traduzidos. Aponte para os originais em inglês. |
| "Versão do .ff = 0x…" | O arquivo não é do MW2 de Xbox 360 (ex.: `.ff` de PC, de PS3 ou de outro CoD). |
| O texto aparece em inglês no jogo | A linha não tem tradução, a tradução não coube (o **📏 Espaço** lista) ou é um dos poucos textos usados por outros recursos. |
| Aparece `?` no lugar de uma letra | O caractere não existe na fonte do jogo. Veja o **Sanity Check**. |
| Aparece um quadrado/ícone errado no lugar do botão | Confira o ícone de botão com **Copiar Inglês** (seção 11). |
| "Tem assinatura digital" | É um `.ff` do multiplayer, que não pode ser alterado. |
| O `legal.bik` ou o `intro_credits_load.bik` continua em inglês | Confira o campo do vídeo no alto do Studio e compile de novo (ou rode o instalador). |
| O jogo trava ao carregar uma fase | Rode o **Sanity Check** (`&&1` errado) e teste o `.ff` daquela fase sozinho. |
| O `.bat` diz que o `.exe` está aberto | Feche o Studio e rode o `.bat` de novo. |
| Algo deu erro e fechou | Veja o `studio_crash_report.log` (programa) ou o `install_crash.log` (instalador). |
