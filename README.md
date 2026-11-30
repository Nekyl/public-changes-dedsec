# VIctory Engine Deck · Multi-GPU (NVIDIA RTX v20 PGO, AMD RDNA2+ e AMD RX 580)

> **Novo em v2.3.1 (`v20 PGO TURBO` - Rumo a 20 FPS NVIDIA):** Atualização completa do motor NVIDIA para a base **`VIctory-NVIDIA v2026.11.29.05`** (`41adb55`) + **8 PRs de CPU hotpath** (`#3476` `SWEEP_ASIDE`/`BURY_ASIDE`/`QUEUE_POST`, `#3480`, `#2605`, `#3105` AVX2 `watch`, `#3108`, `#3109`, `#3395`, `#3500` eliminando engasgos de 55 ms) + **7 commits Wave32 DXIL NVIDIA (`#3501`)** + **6 commits `VICTORY_THIN` (`#3502`)** + **controles in-memory da engine RAGE 9 (`VIctory-Hydra`)** (`Sombras 1024px`, `Volumetria 128px`, `LOD Scale`, `Small Cull` e `Vehicle LOD`) + **PGO LLVM `x86-64-v3`**.
>
> **Medido na RTX 3060 12 GB + Ryzen 5 5600GT (6 núcleos, 1080p DLSS 4 Preset K, FrameGen OFF, HUD F3 ON):**
> - **Prisão:** subiu de `14,74` (`v19 PGO`) para **`17,88 FPS` (`Perf K`, `MAX 20`)** e **`18,94 FPS` `final12` / `19,4 NATIVE` (`MAX 21` em `Ultra K`, `+28,5%`, `1% low 16`, `51,5 ms/quadro`)** com iluminação e cabelo intactos (`mean=62,7 / p50=39`).
> - **Mundo aberto (Leonida Keys, `~6.000 draws`):** subiu de `12,77` (`v19 PGO`) para **`15,05 FPS` `final12` / `16,6 NATIVE` (`Perf K`, `+17,9%`)** e **`15,09` média / `17,0 pico` (`Ultra K`, `+21,5%`)**, com `preparing` reduzido de `56,95 → 44,5 ms` (`-21,9%`) e `recording_cpu` reduzido em `-49 ms`. Em CPUs de 8+ núcleos / RTX 40–50 supera **20–35+ FPS nativos** (e **30–38 FPS** na RTX 3060 / **60–120+ FPS** em RTX 40–50 com FrameGen opcional).
>
> Nenhum arquivo proprietário do jogo ou DLL de terceiros é hospedado neste repositório — o jogo vem da sua instalação local e os SDKs oficiais (Microsoft Direct3D 12 Agility SDK 1.620.2, NVIDIA Streamline/DLSS e AMD FidelityFX SDK v2.4.0) são baixados diretamente das fontes oficiais pelo botão **DEPENDÊNCIAS**.

## Início Rápido (VIctory Engine Deck)

1. Clone ou baixe este repositório (`git clone https://github.com/luiksksk/public-changes-dedsec.git`).
2. Abra **`Iniciar-Victory-Deck.cmd`** com dois cliques (baixa e instala **Python 3.12** e **Pillow** automaticamente se faltarem — ignora o atalho vazio da Microsoft Store). Na primeira execução ele também cria na **Área de Trabalho** o atalho **`VIctory Engine Deck`**, já com o ícone oficial do emblema do launcher.
3. Clique em **`DEPENDÊNCIAS`** (ou **`BAIXAR DEPS!`**) no topo do launcher e depois em **`BAIXAR TUDO FALTANDO`** para baixar automaticamente em 1 clique — **sem precisar de Rust nem Visual Studio**:
   - os runtimes pré-compilados oficiais **`victory.exe`** (NVIDIA RTX / AMD RDNA2+) e **`victory-rx580.exe`** (AMD RX 580 sem Mesh Shaders);
   - o **Direct3D 12 Agility SDK (`D3D12Core.dll`)** oficial da Microsoft;
   - **NVIDIA Streamline + DLSS 4** (para placas RTX) e **AMD FidelityFX SDK v2.4.0** (`FSR` + `FSR 3 Frame Gen 2x` para AMD e NVIDIA).
   *(Opcional: quem quiser compilar o motor **`v20`** completo com todos os PRs de CPU, Wave32 DXIL, Hydra RAGE 9 e HUD F3 colorido direto do código-fonte pode rodar [`ferramentas/compilar-v19-e-rx580.ps1`](ferramentas/compilar-v19-e-rx580.ps1) `-Alvo v20`.)*
4. Clique em **`ALTERAR`**, aponte para a pasta do seu jogo (`game_scarlett_master.exe`), escolha o motor da sua placa, rode **`PRÉ-COMPILAR TUDO`** na primeira vez e clique em **`INICIAR JOGO`**.

### Recursos Principais do Launcher (`launcher/`)

| Recurso | Descrição |
| --- | --- |
| **Multi-GPU (3 Motores)** | **NVIDIA RTX (`v20 PGO` + Wave32 DXIL + Hydra RAGE 9 + `SWEEP/BURY/QUEUE` + DLSS 2x–6x)**, **AMD RDNA2+** (`Wave64` nativo) e **AMD RX 580 / Sem Mesh Shaders** (`bymsec/victory-rx580`, `THIN=1`, listas `skip_*` anti-travamento, overflow 8 GB e patches de LOD/sombras). |
| **Configurações em 4 Abas** | Menu organizado em **Imagem**, **Tela e Controles**, **Luz e Efeitos (inclui Hydra RAGE 9: Sombras, Volumetria, LOD, Small Cull)** e **Motor** (P-Cores, Placed Order, Pacote Turbo `v20`, Relay, Card Steps, Soft Views, `RO_BAR` ReBAR PCIe 4/5 e troca opcional de `.exe`). |
| **Patch `v20` Completo** | [`patches/VIctory-NVIDIA-v2026.11.29.05-rtx3060-v20.patch`](patches/VIctory-NVIDIA-v2026.11.29.05-rtx3060-v20.patch) sobre `VIctory-NVIDIA v2026.11.29.05` (`41adb55`): 8 PRs de CPU hotpath (`#3476/#3480/#2605/#3105/#3108/#3109/#3395/#3500`), Wave32 DXIL (`#3501`), `VICTORY_THIN` (`#3502`), Hydra RAGE 9, HUD F3 colorido, `CardCpu::Lazy` e leitura NVMe `OVERLAPPED`. |
| **Aquecimento de Cache** | Botões dedicados **`AQUECER SHADERS`**, **`AQUECER PIPELINES`** e **`PRÉ-COMPILAR TUDO`** com barra de progresso em tempo real, aviso contra cache frio (1–2 FPS) e caches isolados por arquitetura. |
| **Limpeza de RAM (40s)** | Aplica `EmptyWorkingSet` no processo do jogo sob pressão de RAM (`>= 78%` ou `< 5 GiB` livres). É opcional: em PCs com 32 GB+ pode ser desativada nas configurações para eliminar qualquer pausa residual. |
| **Atualizador pelo GitHub** | Botão **`ATUALIZAÇÕES`** verifica novos commits no repositório `luiksksk/public-changes-dedsec` automaticamente ao abrir e aplica a atualização em 1 clique (via `git pull --ff-only` ou ZIP oficial do GitHub com backup automático, preservando suas configurações, saves e caches). |
| **Gerenciador de Dependências** | Botão **`DEPENDÊNCIAS`** verifica e instala pacotes Python, Microsoft Agility SDK 1.620.2, NVIDIA DLSS, AMD FidelityFX SDK v2.4.0 e os runtimes oficiais. |

> **Avisos importantes**
>
> - **AMD RX 580 / Polaris / GCN:** a cobertura testada é apenas **RX 580 8 GB**. Em placas com menos VRAM, presets agressivos ou drivers antigos, pode ocorrer **GPU hang / tela preta**. Recomenda-se **8 GB de VRAM** e **16 GB de RAM** no mínimo; o perfil `1280x720` com FSR `ultra-performance` é o mais estável.
> - **Limpeza de RAM:** não há garantia de ausência de stutter em todos os cenários. Se notar pausas periódicas, desative a limpeza automática nas configurações.
> - **Versão exibida:** o número vem de `launcher/version.json`. Para builds locais sem `git`, o commit instalado é lido de `%LOCALAPPDATA%\VictoryEngineDeck\install-state.json`.

### Prévia da Interface

| NVIDIA RTX (`v20 PGO TURBO`) | AMD RX 580 (`Sem Mesh Shaders`) |
| --- | --- |
| ![Deck NVIDIA](launcher/preview/deck-nvidia.png) | ![Deck RX 580](launcher/preview/deck-rx580.png) |

| Gerenciador de Dependências | Atualizador GitHub |
| --- | --- |
| ![Dependências](launcher/preview/deck-deps.png) | ![Atualizações](launcher/preview/deck-updates.png) |

### Compilação Manual dos Runtimes (Opcional)

Se preferir compilar o motor **`v20`** localmente pelo terminal (requer Git, Rustup e Visual Studio C++ Build Tools):

```powershell
# Compila victory.exe (v20 RTX/RDNA2+ com patch completo) e victory-rx580.exe (AMD RX 580 sem Mesh Shaders)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\ferramentas\compilar-v19-e-rx580.ps1 -Alvo ambos
```

---

## Histórico e Diagnóstico Técnico Anterior (RTX 3060)

O manual explica como compilar no Windows e iniciar com sua instalação completa do jogo. A variante experimental `CoresPlanas` mostrou parte da rua durante a abertura na RTX 3060. A primeira cutscene com texturas e iluminação completas continua em investigação. [Manual de instalação e uso](MANUAL.md) · [Medições da CPU e da GPU](docs/diagnostico-rtx3060.md)

Scripts para compilar o VIctory no Windows e iniciar a instalação local de GTA VI para Xbox. As variantes de execução e diagnóstico originais usam a revisão `015d45bf`. A sonda HDR usa a revisão `35b054ec`. O Cargo gera o executável na máquina de quem for usar. Os arquivos do jogo vêm da própria instalação. [Base de execução](https://github.com/Marvisak/VIctory/tree/015d45bfff4d82e7afad89afe10dd24e5a402ef8) · [Base da sonda](https://github.com/Marvisak/VIctory/tree/35b054ec038c11bc8a0de66b1eee764b1ad4f101)

## Até onde o jogo chegou

Quem está investigando texturas, iluminação, personagens ou uso da GPU já pode compilar a variante experimental `Materiais` e comparar o resultado com a rua em cores planas. [Guia técnico e medições](docs/materiais-rtx3060.md) · [Issue da equipe](https://github.com/luiksksk/gta6-victory-rtx3060/issues/2)

**Para ver a rua em 3D, use a variante experimental `CoresPlanas`.** Em modo Series X na RTX 3060, a janela mostrou a pista, postes, fios e a estrutura de um prédio com a câmera em movimento. Parte das superfícies continua preta. [Manual de cores planas](MANUAL.md#mostrar-a-rua-em-cores-planas)

Em modo Series X, a variante experimental `Geometria` mostrou na janela uma silhueta humana, cabos e partes da rua. Ela exibe um alvo de cor intermediário do jogo após a primeira submissão de malhas. A iluminação e grande parte do cenário continuam ausentes. Em um teste separado, os shaders locais 2400, 2401 e 2402 passaram pelo validador e pelo driver na integração #414. [Como experimentar](MANUAL.md#ver-a-geometria-da-cena) · [Resultados por shader](docs/geometria-e-wave64.md)

Com GTA VI para Xbox v1.0.2.1 e uma GeForce RTX 3060 de 12 GB, a correção eliminou a piscada periódica nas seis capturas afetadas durante a configuração. O jogo gravou o perfil, passou pela configuração na reinicialização e entrou na primeira missão. A janela mostrou os créditos de abertura sobre fundo preto, com áudio estéreo do jogo. O cenário, os personagens e suas texturas continuaram invisíveis. Movimento, câmera e cinco minutos de jogo no mundo aberto ainda precisam de validação visual.

| Variante | Resultado observado |
| --- | --- |
| `Execucao` | Corrige a tabela de descritores compartilhada pelos shaders. Foi a variante usada para registrar os créditos e o áudio da introdução. |
| `Diagnostico` | Adapta algumas operações Wave64, prepara pipelines observados e captura os primeiros quadros com malhas 3D. No teste isolado do catálogo, a RTX aceitou 25 dos 321 pipelines de compute que a variante padrão perdeu por exigir Wave64. Os 28 primeiros quadros 3D capturados em um ensaio anterior no modo Series X continuaram escuros. |
| `SondaHDR` | Variante de investigação sobre `35b054ec`. Mede as texturas HDR, os argumentos de compute e a composição nos quadros após o letreiro. [Instruções para reproduzir](docs/diagnostico-rtx3060.md#reproduzir-a-sonda) |

## Compilar

Use Windows 10 ou 11 x64, CPU com AVX2 e GPU Direct3D 12 com Shader Model 6.6 e suporte a mesh shaders. Instale o Git, o Rust via rustup para `x86_64-pc-windows-msvc` e as ferramentas de compilação do Visual Studio com a carga de trabalho **Desenvolvimento para desktop com C++** e o Windows SDK.

Abra o PowerShell para baixar e compilar o projeto.

```powershell
git clone https://github.com/luiksksk/public-changes-dedsec.git
cd public-changes-dedsec
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\VIctory.ps1 -Acao Compilar
```

O script busca o commit exato do VIctory, aplica o patch, confere a árvore Git e compila com Rust `1.98.1` e `Cargo.lock`. A opção `RemoteSigned` aplica-se ao processo de PowerShell desse comando. As fontes e a compilação ficam em `%LOCALAPPDATA%\VIctory-RTX3060-Publico`.

## Executar

Ao iniciar, o lançador aguarda a pré-compilação dos shaders identificáveis na instalação. O terminal mostra a porcentagem e quantos shaders o VIctory traduziu ou rejeitou. Na v1.0.2.1, a variante padrão traduziu 22.160 dos 25.985 shaders. O cache fica na máquina do usuário. [Como funciona a preparação](MANUAL.md#3-abra-o-jogo)

Nos 30 segundos após a legenda de localização, os erros e descartes da primeira missão citaram 239 shaders por hash. Para 76 deles, o relatório registrou chamadas descartadas por quadro. A investigação também identificou a que correspondem os números 2400, 2401 e 2402 nas duas contagens do arquivo. [Resultados na RTX 3060](docs/shaders-e-wave64.md) · [Lista dos 239 shaders](docs/shaders-eventos-30s.csv)

Dos 22.160 shaders traduzidos, 21.839 criaram pipeline em testes isolados na placa. Os 321 recusados exigiam Wave64. O validador do Windows SDK também encontrou erros em 179 shaders aceitos pelo driver. [Teste por estágio e por hash](docs/shaders-e-wave64.md#teste-de-todos-os-shaders-traduzidos)

Aponte o lançador para a pasta que contém `game_scarlett_master.exe`. O caminho abaixo é um exemplo.

```powershell
.\Iniciar-VIctory.cmd -PastaJogo "D:\Jogos\GTA VI"
```

Também é possível abrir `Iniciar-VIctory.cmd` com dois cliques e informar a pasta. Cada variante mantém seus próprios saves e configurações em `%LOCALAPPDATA%\VIctory-RTX3060-Publico\dados` e seus arquivos de cache em `cache`.

Para começar com uma cópia de um perfil do VIctory, informe a pasta que contém a subpasta do título `7952987A`. Na primeira execução, o lançador copia `saves` e `storage\settings` para o perfil da variante. Nas seguintes, use apenas `-PastaJogo`.

```powershell
.\Iniciar-VIctory.cmd -PastaJogo "D:\Jogos\GTA VI" -PerfilOrigem "D:\Perfis\VIctory\data"
```

## Investigar a tela preta

Compile a variante de diagnóstico e confira a configuração antes de abrir o jogo. O parâmetro `-Console series-s` permite repetir o ensaio nesse modo na mesma placa.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\VIctory.ps1 -Acao Compilar -Variante Diagnostico
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\VIctory.ps1 -Acao Config -Variante Diagnostico -PastaJogo "D:\Jogos\GTA VI"
```

Para registrar a imagem apresentada e os alvos de cor intermediários, execute os comandos abaixo em uma sessão do PowerShell.

```powershell
$capturas = Join-Path $env:LOCALAPPDATA ("VIctory-RTX3060-Publico\capturas\" + (Get-Date -Format yyyyMMdd-HHmmss))
New-Item -ItemType Directory -Path $capturas | Out-Null
$env:VICTORY_CAPTURE = $capturas
$env:VICTORY_CAPTURE_MESH_FRAMES = "16"
$env:VICTORY_DUMP_MESH_TARGETS = "1"
$env:VICTORY_QUEUE_TRACE = "1"
.\Iniciar-VIctory.cmd -Variante Diagnostico -Console series-s -PastaJogo "D:\Jogos\GTA VI"
```

Os arquivos `frame-N.png` registram os quadros apresentados. Os nomes com `mesh-rtv` identificam alvos de cor de uma etapa anterior. No ensaio em modo Series S, um desses alvos tinha pixels coloridos, e os 16 quadros apresentados continuaram escuros.

## Origem e licença

Os patches modificam o VIctory, de Marvisak e colaboradores. Os scripts e as modificações publicados aqui seguem a mesma licença, **GPL-3.0-or-later**. [Projeto VIctory](https://github.com/Marvisak/VIctory) · [Texto da licença](LICENSE)
