# Changelog — 25 to Life NX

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
