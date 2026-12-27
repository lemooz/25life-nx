# Changelog — 25 to Life NX

## v1.0.3 — 2026-12-27

### Correção Definitiva da Quebra de Vértices no Hardware Real (Tegra X1 Maxwell `LDC`)
- **Causa raiz comprovada no SASS Maxwell (`9c02fd2f23ad396a_dk5.bin`)**: os 5 vertex shaders de skinning de *25 to Life* (`Shader @0x415410`, 93 instruções) indexam matrizes de bones via `c[clamp(a0 + 128, 0, 191)]`. O compilador `uam` gerava 16 instruções `LDC mode=0 c[0x2][R3+imm]` que, no hardware real Tegra X1 (Maxwell GM20B), são **warp-uniform** — quando vértices de bones diferentes (tronco, ombro, braço esquerdo/direito) compartilham o mesmo warp de 32 threads, o hardware aplica a matriz de bone de uma única lane para o warp inteiro, gerando os espinhos na jaqueta/braços (enquanto o decompilador do Ryujinx traduzia `LDC` para acesso por-thread em Vulkan, mascarando o bug).
- **Correção (`host-switch/gl_shader.cpp` + `host-switch/dk_backend.cpp`)**: `VC` (`b0`, 192 constantes `vec4` do vertex shader) rebaixado para `readonly buffer VC` (SSBO) no estágio de vértice e vinculado via `dkCmdBufBindStorageBuffer(cmd_, DkStage_Vertex, 0, ...)`, fazendo o `uam` emitir cargas globais por-thread (`LDG`) 100% seguras contra divergência de warp no Tegra X1. `kDkshCacheVersion` incrementado para `6`.

## v1.0.2 — 2026-12-27

### Correção Gráfica de Vértices (`deko3d`), Swap Visual de Botões e Carregamento Mais Rápido
- **Pipeline de vértices `float4` + `base_vertex = 0` (`XBE_RAW_VERTICES=0` em `host-switch/CMakeLists.txt`)**: alinhado ao pipeline comprovado do `dfjamny-nx`, convertendo todos os atributos de vértice em `4x32 Float` com `base_vertex = 0` na CPU, eliminando `vertexOffset` negativo em `dkCmdBufDrawIndexed`, leituras de atributos inteiros/compactados (`Sint`/`Snorm`/`Uint`) e incompatibilidades de `uam` no hardware Tegra X1. `kDkshCacheVersion` incrementado para `5` para invalidar automaticamente shaders antigos no SD.
- **Ring buffers `CpuUncached | GpuCached` (`host-switch/dk_backend.cpp`)**: alinhado ao `dfjamny-nx` para `stream_` e `ubo_`, eliminando qualquer risco de coerência parcial de cache D-cache ARM64 em uploads dinâmicos de vértices, índices e matrizes de bones.
- **Swap visual de botões (`port/src/game/button_icons.cpp` + `host-switch/dk_backend.cpp`)**: carrega os ícones `32x32` BC2/DXT3 (`SCREENS\BUTTON1..4.DXD` — A, B, X, Y) diretamente do `main.hog` do usuário na inicialização e troca os ícones visualmente em tempo real na tela ao ativar **Swap A/B** ou **Swap X/Y** no menu do port.
- **Otimização de carregamento no SD (`sdk/XboxXBE-Recomp/runtime/kernel/files.cpp`)**: buffer stdio de `256 KB` (`setvbuf`) em handles somente leitura (`.hog`/`.xmv`), eliminação de `fseeko()` redundante em leituras sequenciais (evitando descarte constante do buffer do newlib) e bounce buffer de até `4 MB` para reduzir syscalls IPC de leitura no Horizon OS.

## v1.0.1 — 2026-12-27

### Correção de Quebra de Vértices no Hardware Real (Switch OLED)
- **`host-switch/CMakeLists.txt` (`XBE_RENDER_THREAD=0`) + `25ToLifeNX.ini`**: Upload de vertex buffers passado para execução síncrona na thread principal durante `Draw()`. A engine Octane (*25 to Life*) atualiza vertex buffers dinâmicos/skinned de personagens diretamente em memória guest sem `D3DResource_BlockUntilNotBusy`; com `render_thread = 1`, o Core 1 sobrescrevia os vértices do frame `N+1` enquanto o Core 2 ainda lia o frame `N`, causando espinhos/quebra de vértices na jaqueta e braços do Freeze durante movimentação no Switch OLED.
- **`host-switch/dk_backend.cpp` (`NextSegment`)**: Adicionado `DkBarrier_Primitives` + `DkInvalidateFlags_L2Cache` ao envolver segmentos dos ring buffers `GpuCached` (`stream_` e `ubo_`), impedindo leitura de linhas obsoletas da cache L2 da GPU Tegra X1 para vértices, índices e matrizes de bones (UBOs) em voltas subsequentes do ring.
- **Compatibilidade com Auto-Updater**: A correção de sincronismo está embutida no próprio `25ToLifeNX.nro` (`XBE_RENDER_THREAD=0`), garantindo eficácia imediata ao atualizar de `v1.0.0` para `v1.0.1` pelo auto-updater mesmo mantendo o `25ToLifeNX.ini` antigo no cartão SD.

## v1.0.0 — 2026-12-27

### Implementação Inicial e Port Funcional
- **Auditoria e extração somente leitura**: Validada a XISO original (`25 to Life (USA).iso`, `default.xbe` SHA-1 `86ea48a7dfebcd5b863a28bc2d3b69dcd27aa603`, Title ID `0x45530018`, XDK `5849`, `153/153` ordinais de kernel suportados).
- **Descoberta de símbolos XDK 5849**: Criado `tools/find_symbols.py` (validado contra *Marvel Nemesis* com 100% de precisão), resolvendo `166` símbolos XDK e `12/12` ponteiros `[data]` em `port/config/game.toml`.
- **Recompilação estática**: `21.900` funções (`1.054.236` instruções x86) levantadas em `128` partições C++ via `xbe_recomp.exe` e compiladas para ARM64 (`devkitA64` GCC 16.1.0 + `libdeko3d` + `LTO` + `patch_gcs.py`).
- **Correções específicas de *25 to Life***:
  - `port/src/game/hooks.cpp` + `port/src/d3d/d3d8.cpp`: Hooks de `D3DDevice_GetOverlayUpdateStatus` (`0x2DAA90`), `D3DDevice_UpdateOverlay` (`0x2DAAB0`) e `D3DDevice_GetDisplayFieldStatus` (`0x2CEB30`, VBlank 60 Hz) habilitando reprodução completa de todos os vídeos `.xmv`.
  - `port/src/d3d/d3d8.cpp`: Suporte a `NV097_SET_VERTEX4F` (`0x1518..0x1528`) e `NV097_SET_VERTEX3F` (`0x1500..0x150C`) no parser `Walk()` para quads imediatos de UI/mensagens.
  - `port/src/game/hooks.cpp`: Hook offline de `XOnlineGetUsers` (`0x2E10B6`) resolvendo o falso erro de "disco sujo" durante `UIXCreateEngine("z:\ttl.uix")`.
  - `sdk/XboxXBE-Recomp/runtime/kernel/files.cpp`: Correção de overflow 32-bit em `NtQueryVolumeInformationFile` (`1,5 GiB` livres / `0x18000` blocos) habilitando criação e persistência de perfis/saves.
- **Auto-Updater**: Integrado `host-switch/updater.cpp` apontando para `https://api.github.com/repos/lemooz/25life-nx/releases/latest`.
- **Ícone e Forwarder NSP**: Ícone 256×256 decodificado diretamente do `$$XTIMAGE` do `default.xbe`; forwarder legítimo `25ToLifeNX.nsp` gerado via `nton` + `hacBrewPack` com `prod.keys` do console.
- **Validação Ryujinx 1.3.2**: Confirmados visualmente vídeos de abertura, tela de loading, criação/carregamento de perfil salvo, Menu Principal 3D e gameplay 3D da Missão 01 (*Warehouse*).
