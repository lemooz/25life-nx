# Arquitetura — 25 to Life NX

## Visão Geral

**25 to Life NX** é uma recompilação estática nativa (x86-32 → C++20 → ARM64 / Tegra X1) do executável original de Xbox (`default.xbe`, Title ID `0x45530018`, XDK `5849`) executando diretamente sobre Horizon OS (`libnx`) sem emulador de CPU.

## Camadas da Arquitetura

1. **Código do Jogo Recompilado (`port/generated/game/`)**:
   - Gerado a partir do `default.xbe` do usuário via `xbe_recomp.exe` em 128 unidades de tradução C++ (`x86_recomp.0.cpp` .. `x86_recomp.127.cpp`) + tabela de despacho (`x86_func_mapping.cpp`).
   - Compilado com `devkitA64` (`aarch64-none-elf-g++ 16.1.0`, `-O2`, `-fno-strict-aliasing`, `-fsigned-char`, opção `-DPORT_LTO=ON`).

2. **Runtime Portátil & Kernel HLE (`sdk/XboxXBE-Recomp/runtime/`)**:
   - Implementa os 153 ordinais do `xboxkrnl` importados pelo jogo, gerenciamento de memória virtual guest de 64 MB, threads, sincronização, sistema de arquivos virtual (`D:\` → `game/`, `T:\` / `E:\UDATA\45530018\` → `saves/`, `Z:\` → cache) e stubs seguros de `XNet`/`XOnline`.

3. **Camada Específica do Título (`port/`)**:
   - `port/config/game.toml`: Mapeamento de símbolos XDK 5849 e ponteiros `[data]` resolvidos para o `default.xbe` de *25 to Life* (`tools/find_symbols.py`).
   - `port/src/d3d/`: HLE Direct3D 8 + tradução de shaders NV2A + thread dedicada de renderização (`render_thread.cpp`).
   - `port/src/sound/`: HLE DirectSound 8 + mixer + downmix 5.1 → estéreo.
   - `port/src/game/hooks.cpp`: Hooks específicos para compatibilidade da engine Octane.
   - `port/src/common/`: Port Menu em Dear ImGui (`L3+R3` ou `Minus+R3`), configurações (`25ToLifeNX.ini`), controles e aspecto widescreen/OLED.

4. **Host Nintendo Switch (`host-switch/`)**:
   - **Vídeo**: `dk_backend.cpp` (`libdeko3d` + `glslang` + `SPIRV-Cross` + `uamlib` com cache persistente em `cache/`), com backends secundários `gl_backend.cpp` (`switch-mesa`) e `soft_backend.cpp`.
   - **Áudio**: `audio.cpp` (`libnx` `audren` a 48 kHz).
   - **Entrada**: `input.cpp` (`libnx` HID para Handheld, Joy-Con e Pro Controller + HD Rumble).
   - **Clocks & Telemetria**: `clocks.cpp` (clocks stock `0/0/0` por padrão, meta 30 FPS V-Sync, detector de stall e censo de threads).
   - **Auto-Updater**: `updater.cpp` conectado via Horizon SSL + BSD sockets a `https://api.github.com/repos/lemooz/25life-nx/releases/latest` (não-bloqueante, silencioso quando offline).

5. **Empacotamento e Forwarder (`switch/25ToLifeNX/` + `25ToLifeNX.nsp`)**:
   - NRO instalado em `sdmc:/switch/25ToLifeNX/25ToLifeNX.nro` com pós-processamento `patch_gcs.py` (neutralização de instruções GCS/SME da libgcc do GCC 16 para compatibilidade com Ryujinx).
   - Forwarder `.nsp` legítimo gerado via `nton` apontando para `/switch/25ToLifeNX/25ToLifeNX.nro`, assinado com `prod.keys` do console e usando o ícone 256×256 decodificado do `$$XTIMAGE` do próprio `default.xbe`.
