# 25 to Life NX

Port nativo de **25 to Life (Original Xbox, NTSC-U)** para **Nintendo Switch / Switch OLED (Atmosphère)**, utilizando recompilação estática x86 → ARM64 C++20 (`XboxXBE-Recomp`) e renderização nativa **`deko3d`**, sem emulador e sem necessidade de overclock.

> [!IMPORTANT]
> **Traga sua própria cópia do jogo.** Nenhum arquivo proprietário (`.iso`, `default.xbe`, `.hog`, `.xmv`, chaves ou `.nsp`/`.nro`) é distribuído no repositório GitHub.

## Recursos

- **Recompilação Estática ARM64 (`devkitA64` + LTO)**: `21.900` funções levantadas para C++ nativo.
- **Renderizador Nativo `deko3d`**: Com compilação de shaders via `uamlib`, cache persistente em `cache/`, thread de renderização dedicada e suporte completo a vídeos `.xmv` (overlay YUY2).
- **Clocks Stock (Sem Overclock)**: `cpu_clock = 0`, `gpu_clock = 0`, `mem_clock = 0`, meta de 30 FPS estáveis com V-Sync, 720p portátil / 1080p dock e modo OLED (`oled_screen = 1`).
- **Áudio & Controles Nativos**: `audren` 48 kHz + DirectSound HLE, Joy-Con / Pro Controller / Handheld + HD Rumble.
- **Port Menu In-Game**: Pressione **`L3 + R3`** ou **`(-) + R3`** para ajustar resolução, widescreen, brilho OLED, V-Sync, FPS cap, contador de FPS, controles e verificar atualizações.
- **Auto-Updater Integrado**: Verifica automaticamente novas releases em `https://github.com/lemooz/25life-nx` sem bloquear o boot (silencioso quando offline).

## Instalação no Nintendo Switch OLED (Atmosphère)

1. Copie a pasta `switch/25ToLifeNX/` para a raiz do seu microSD:
   ```text
   sdmc:/switch/25ToLifeNX/
   ├── 25ToLifeNX.nro
   ├── 25ToLifeNX.ini
   ├── game/
   │   ├── default.xbe
   │   └── data_xbox/
   ├── saves/
   ├── cache/
   └── logs/
   ```
2. Instale `25ToLifeNX.nsp` via **DBI** ou **Tinfoil** para abrir direto da tela inicial (ou inicie o `.nro` segurando **R** em **Title Takeover** — nunca pelo Álbum/Applet Mode).

## Documentação

- [TECHNICAL_AUDIT.md](TECHNICAL_AUDIT.md) — Auditoria técnica da XISO e dos projetos anteriores.
- [ARCHITECTURE.md](ARCHITECTURE.md) — Arquitetura do port.
- [BUILD.md](BUILD.md) — Instruções reproduzíveis de compilação e geração do NSP.
- [ROADMAP.md](ROADMAP.md) — Planejamento por etapas.
- [TESTING.md](TESTING.md) — Resultados verificados no Ryujinx e checklist de hardware real.
- [CHANGELOG.md](CHANGELOG.md) — Histórico de alterações.
