# Auditoria Técnica — 25 to Life NX (Original Xbox → Nintendo Switch)

Data: 2026-12-27

## 1. Inventário da XISO Original (`25 to Life (USA).iso`)

- **Caminho preservado (somente leitura)**: `xiso/25 to Life (USA).iso`
- **Tamanho**: `1.169.424.384` bytes (`1.115,25 MB`)
- **Formato**: XISO / XDVDFS (`MICROSOFT*XBOX*MEDIA` no offset `0x10000`, `root_sector=264`, `root_size=104`)
- **Total de arquivos**: `29` arquivos em `6` diretórios (`1.114,71 MB` totais; `27` arquivos / `1.056,76 MB` extraídos após excluir `dashupdate.xbe` e `update.xbe`).

### Executável Principal (`default.xbe`)

| Campo | Valor |
| --- | --- |
| Tamanho | `4.382.720` bytes (`4,18 MB`) |
| SHA-1 | `86ea48a7dfebcd5b863a28bc2d3b69dcd27aa603` |
| SHA-256 | `47948198f21b93d1a454b875f23cb57400e019e7bb83b23e864bcd303309ad29` |
| Title ID | `0x45530018` (`25 To Life`) |
| Região | `0x00000003` (NTSC-U / NTSC-J) |
| Versão | `0x00000002` |
| XboxSignatureKey | `0414F35BA5F6E278C5DFE8071063C629` |
| XDK Version | `1.0.5849` (todas as 13 bibliotecas) |
| Base / ImageSize | `0x00010000` / `0x00477A40` |
| Entry Point (Retail XOR `0xA8FC57AB`) | `0x0026CE99` |
| Kernel Thunk (Retail XOR `0x5B6D40B6`) | `0x003784E0` |
| Seções (18) | Código: `.text`, `D3D`, `XONLINE`, `XNET`, `D3DX`, `XGRPH`, `DSOUND`, `WMADEC`, `XMV`, `XPP`; Dados: `.rdata`, `.data`, `XON_RD`, `DOLBY`, `.data1`, `$$XTIMAGE`, `$$XSIMAGE`, `.XTLID` |
| Imports de Kernel | `153` ordinais — **`153/153` (100%) implementados** no runtime `XboxXBE-Recomp` |

### Bibliotecas XDK 5849 Linkadas
`XAPILIB`, `UIX`, `D3D8`, `XBOXKRNL`, `XONLINES`, `LIBCPMT`, `LIBCMT`, `D3DX8`, `XGRAPHC`, `DSOUND`, `XMV`, `XVOICE`, `VOICMAIL`.

### Estrutura de Dados do Jogo
- **Engine**: Proprietária **Octane** (Avalanche Software / Ritual Entertainment). Sem código-fonte público ou port comunitário prévio.
- **Arquivos `.hog` (`678,62 MB`)**: `main.hog` (`461,00 MB`), `english.hog` (`96,60 MB`), `common.hog` (`62,50 MB`), `music.hog` (`54,67 MB`), `menu.hog` (`3,68 MB`), `say.hog` (`0,17 MB`), armazenando modelos/texturas `.dbl`, configs `.var` e scripts `.sx`.
- **Vídeos `.xmv` (`364,35 MB`)**: 16 arquivos em `data_xbox/fmv/ntsc/` e `data_xbox/fmv/usa/`.
- **Interface 720p / Xbox Live**: `data_xbox/ttl.uix` e `data_xbox/ttl720p.uix` (`9,59 MB`).
- **Áudio**: `data_xbox/sound/dsstdfx.bin` (`18.608` bytes) + `DSOUND 5849` + `WMADEC 5849`.

## 2. Auditoria Comparativa dos Projetos Anteriores

### `heronemesis-nx` (Marvel Nemesis NX)
- **Base**: `TGP482/XboxXBERecomp` (`xbe_recomp.exe`, C++20) + `host-switch/` (`libnx` + `deko3d` + `uamlib` + `glslang` + `SPIRV-Cross` + `audren` + Dear ImGui Port Menu + Auto-Updater).
- **Reaproveitado**: Arquitetura modular (`host-switch/`, `sdk/XboxXBE-Recomp/`, `third_party/`, `port/`), pipeline de build Windows/MSYS2 (`build_switch.ps1`, `build_switch.sh`), `patch_gcs.py` (GCC 16 → Ryujinx), `test_ryujinx.ps1`, `clocks.cpp` (política stock `0/0/0` + stall detector), `updater.cpp` (adaptado para `lemooz/25life-nx`).

### `dfjamny-nx` (Def Jam: Fight for NY NX)
- **Base**: `sp00nznet/xboxrecomp` (Python/Capstone → C11) + `markaurel13/defjamHD_nx` (`nv2a_dk` bare-metal, `audout`, 4-core NPDM).
- **Reaproveitado**: `upload_switch_ftp.py` (deploy rápido skip-same-size via FTP), conhecimento de assinatura de saves Xbox Original e política conservadora de validação em clocks stock.
- **Por que não foi escolhida como base primária**: Acoplamento específico aos 36 módulos de Def Jam e maior overhead de CPU na emulação LLE de NV2A comparada ao HLE D3D8 → `deko3d` de `heronemesis-nx` para um título XDK 5849 novo.
