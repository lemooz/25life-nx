# Testes e Validação — 25 to Life NX

> **Política de Honestidade**: Todos os itens abaixo distinguem claramente o que foi **verificado visualmente e via logs no Ryujinx 1.3.2** do que ainda aguarda **validação em hardware real (Nintendo Switch OLED)**.

## 1. Histórico de Execuções no Ryujinx 1.3.2 (deko3d)

| Run | Configuração / Alteração | Resultado Observado |
| --- | --- | --- |
| `run1` | Primeiro NRO (`deko3d`, `patch_gcs.py`) | Boot limpo do NRO, `deko3d` + `audren` + auto-updater (`lemooz/25life-nx`) ativos; junction do SD ainda não apontava para `switch/25ToLifeNX`. |
| `run2` | Junction SD configurado | `153/153` ordinais resolvidos, montou `D:`, `T:`, `U:`, `Z:`, abriu `main.hog`, `menu.hog`, `dsstdfx.bin` e `legal.xmv`; travou após `EnableOverlay 1`. |
| `run3` | Hooks `D3DDevice_GetOverlayUpdateStatus` (`0x2DAA90`) e `D3DDevice_UpdateOverlay` (`0x2DAAB0`) | 1º frame de `legal.xmv` exibido via overlay `deko3d`; XMV pausava no frame 1 por `VBlankCount == 0`. |
| `run4` | Hook `D3DDevice_GetDisplayFieldStatus` (`0x2CEB30`, VBlank 60 Hz) | **Todos os vídeos XMV** (`legal.xmv`, `eidos.xmv`, `credits.xmv`, `intro.xmv`) reproduzidos integralmente a **30 FPS** (~1,0 ms na render thread). |
| `run5` | Execução de 75s até o fim do `intro.xmv` | `intro.xmv` concluído a 30,01 FPS; populou automaticamente o cache `Z:\` (`ttl.uix`, `ttl720p.uix`, `common.hog`, `english.hog`). |
| `run6–run10` | Trace D3D nos frames 30/120 | Identificado que `Walk()` em `d3d8.cpp` ignorava `NV097_SET_VERTEX4F` (`0x1518..0x1528`), ocultando quads imediatos da UI. |
| `run11–run13b` | Correção de `Walk()` (`0x1500..0x1528`) + log em `ShowDirtyDiscError` (`0x1F5F80`) | Tela de **Loading** renderizada com nitidez; erro "dirty or damaged disc" revelado visualmente e rastreado até `XOnlineGetUsers` (`0x2E10B6`) dentro de `UIXCreateEngine`. |
| `run14` | Hook offline `XOnlineGetUsers` (`0x2E10B6`, retorna `S_OK`, 0 usuários) | Erro de disco sujo eliminado; jogo avançou até o fluxo de perfil com parede de tijolos, logo 25 to Life e fontes nítidas. Detectado aviso "not enough free blocks" (overflow 32-bit de `8 GiB` em `NtQueryVolumeInformationFile`). |
| `run15` | Ajuste de espaço livre em `files.cpp` (`1,5 GiB` / `0x18000` blocos) | **Criação e gravação de perfil funcionaram** (`Saving Settings...` → `Current Profile: iii`); **Menu Principal 3D** renderizado em 1080p com rua 3D, pedestres, carros e HUD nítidos. |
| `run16` | Carregamento do perfil salvo + início do Single Player (`01 Warehouse`) | **Perfil salvo recarregado automaticamente**, briefing da Missão 01 exibido e **gameplay 3D completa** (Freeze com pistolas duplas, partículas de fumaça, tiroteio com policiais, trilha *Ghostface Killah feat. Jadakiss - Run*, HUD e movimentação pelo analógico). |

## 2. Matriz de Validação

| Subsistema | Ryujinx 1.3.2 (`deko3d`) | Switch OLED (Hardware Real) |
| --- | --- | --- |
| Inicialização do NRO (`patch_gcs.py`) | ✅ Verificado | ⏳ A validar no console |
| Auto-Updater (`lemooz/25life-nx`, offline-safe) | ✅ Verificado (não bloqueia offline) | ⏳ A validar online no console |
| Carregamento de dados (`.hog`, `Z:\` cache) | ✅ Verificado | ⏳ A validar no console |
| Vídeos `.xmv` + `WMADEC` (Overlay YUY2) | ✅ Verificado (30 FPS) | ⏳ A validar no console |
| Tela de Loading, Menus 3D e Fontes | ✅ Verificado (1080p nítido) | ⏳ A validar no console |
| Gameplay 3D (`01 Warehouse`, tiroteio, HUD) | ✅ Verificado | ⏳ A validar no console |
| Áudio (`audren` 48 kHz + DirectSound HLE) | ✅ Inicializado e tocando trilha/SFX | ⏳ A validar no console |
| Controles (`libnx` HID + script de inputs) | ✅ Verificado | ⏳ A validar Joy-Con/Pro/Rumble |
| Salvamento e carregamento (`UDATA/45530018`) | ✅ Verificado (ciclo completo `run15`→`run16`) | ⏳ A validar no console |
| Forwarder `25ToLifeNX.nsp` | ✅ Estrutura PFS0/NCA validada | ⏳ A instalar via DBI/Tinfoil |

## 3. Procedimento de Teste no Switch OLED (Atmosphère)

1. Copie `switch/25ToLifeNX/` para a raiz do microSD (`sdmc:/switch/25ToLifeNX/`).
2. Instale `25ToLifeNX.nsp` via **DBI** ou **Tinfoil** (ou inicie o `.nro` em **Title Takeover** segurando `R` ao abrir qualquer jogo — nunca em Applet Mode).
3. Verifique boot, vídeos de abertura, criação de perfil, primeira missão (`01 Warehouse`), áudio, controles, salvamento/recarregamento e Port Menu (`L3 + R3` ou `(-) + R3`).
4. Em caso de erro, colete `sdmc:/switch/25ToLifeNX/logs/25tolife_*.log`.
