# ROADMAP — 25 to Life NX (Nintendo Switch OLED)

Alvo: **Nintendo Switch OLED (Atmosphère)** em clocks stock (`1020/307 MHz`, sem overclock), 720p portátil / até 1080p dock, meta de 30 FPS estáveis.

## Etapas

- [x] **Etapa 0 — Auditoria, Extração Segura e Estrutura do Projeto**
  - Auditoria somente leitura de `heronemesis-nx`, `dfjamny-nx` e `25life-nx` (`25 to Life (USA).iso`).
  - Extração somente leitura dos 27 arquivos do jogo (`1.056,76 MB`) para `switch/25ToLifeNX/game/` e `port/assets/default.xbe` (SHA-1 `86ea48a7dfebcd5b863a28bc2d3b69dcd27aa603`).
  - Estruturação de `host-switch/`, `sdk/XboxXBE-Recomp/`, `third_party/`, `port/`, `scripts/`, `tools/` e ícone `port/icon.jpg` decodificado do `$$XTIMAGE`.
- [x] **Etapa 1 — Descoberta de Símbolos XDK 5849 e Recompilação Estática**
  - Geração de `port/config/game.toml` via `tools/find_symbols.py` (`xdk/5849/signatures.toml` + `.XTLID`).
  - Execução de `xbe_recomp.exe` gerando as 128 partições C++ em `port/generated/game/`.
- [x] **Etapa 2 — Compilação do NRO (`deko3d`) e Auto-Updater**
  - Integração do auto-updater apontando para `https://github.com/lemooz/25life-nx`.
  - Compilação do `25ToLifeNX.nro` com `devkitA64` + `libdeko3d` + `LTO` + `patch_gcs.py`.
- [x] **Etapa 3 — Validação no Ryujinx e Correções de Boot / Renderização**
  - Execução automatizada via `tools/test_ryujinx.ps1` com captura de logs e screenshots.
  - Resolução de todos os bloqueios de boot, vídeos `.xmv`, UI `NV097_SET_VERTEX4F`, `XOnlineGetUsers` offline e overflow de blocos livres — validado visualmente até gameplay 3D (`01 Warehouse`).
- [x] **Etapa 4 — Empacotamento SD e Geração do Forwarder `25ToLifeNX.nsp`**
  - Geração do `.nsp` forwarder legítimo assinado com `prod.keys` via `nton` + `hacBrewPack`, apontando para `/switch/25ToLifeNX/25ToLifeNX.nro`.
  - Conferência de integridade da pasta `switch/25ToLifeNX/` e do `.nsp` (PFS0 com 3 NCAs).
- [ ] **Etapa 5 — Validação em Hardware Real (Switch OLED) e Otimizações**
  - Testes em hardware real (Title Takeover e via NSP): boot, menus, gameplay, áudio, controles, saves (`UDATA/45530018`) e FPS em clocks stock.
