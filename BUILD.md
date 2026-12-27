# Instruções de Compilação — 25 to Life NX

## Pré-requisitos (Windows 11)

- **devkitPro** instalado em `C:\devkitPro` com `devkitA64`, `libnx`, `deko3d`, `switch-tools`, `switch-mesa` e MSYS2 (`cmake`, `make`).
- **Python 3.10+** com `capstone`, `tomli`, `Pillow` e `nton` (`pip install capstone tomli pillow nton`).
- Sua cópia legal da XISO **25 to Life (USA)** em `xiso/25 to Life (USA).iso` (`default.xbe` SHA-1 `86ea48a7dfebcd5b863a28bc2d3b69dcd27aa603`).
- `xbe_recomp.exe` (`TGP482/XboxXBERecomp`).

## Passo a Passo Reproduzível

```powershell
# 1. Extrair a XISO (somente leitura) para switch/25ToLifeNX/game/ e port/assets/default.xbe
python tools/extract_xiso.py

# 2. Descobrir símbolos XDK 5849 e gerar port/config/game.toml
python tools/find_symbols.py port/assets/default.xbe sdk/XboxXBE-Recomp/xdk/5849/signatures.toml --out port/config/game.toml

# 3. Recompilar estaticamente default.xbe para port/generated/game/ (128 partições C++)
cd port
& "D:\Projetos Dev\heronemesis-nx\_refs\xbe_recomp_bin\compiler\xbe_recomp.exe" config/game.toml --xdk ..\sdk\XboxXBE-Recomp\xdk
cd ..

# 4. Compilar 25ToLifeNX.nro (deko3d + ARM64 Cortex-A57 + patch_gcs.py)
powershell -ExecutionPolicy Bypass -File scripts/build_switch.ps1 -Renderer dk

# (Opcional: build de produção com LTO)
powershell -ExecutionPolicy Bypass -File scripts/build_switch.ps1 -Renderer dk -LTO

# 5. Testar no Ryujinx 1.3.2 (captura screenshots e logs)
powershell -ExecutionPolicy Bypass -File tools/test_ryujinx.ps1 -Seconds 35 -RunName run1

# 6. Gerar forwarder 25ToLifeNX.nsp legítimo (usando seu prod.keys)
nton build --keys "D:\Downloads\Keys-23.5.0\prod.keys" --name "25 to Life" --publisher "25ToLifeNX" --version "1.0.0" --icon port/icon.jpg --output "D:\Projetos Dev\25life-nx" "/switch/25ToLifeNX/25ToLifeNX.nro"
```

## Deploy para o Switch (FTP ou MicroSD)

- **MicroSD**: Copie `switch/25ToLifeNX/` para a raiz do microSD (`sdmc:/switch/25ToLifeNX/`) e instale `25ToLifeNX.nsp` via DBI/Tinfoil.
- **FTP**:
  ```powershell
  python tools/upload_switch_ftp.py --host <IP_DO_SWITCH> --port 5000
  ```
