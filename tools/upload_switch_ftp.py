"""Fast, resumable/skip-same-size FTP uploader for Nintendo Switch (ftpd / DBI / Sphaira)."""
import argparse
import ftplib
import os
from pathlib import Path


def ensure_remote_dir(ftp: ftplib.FTP, remote_dir: str):
    parts = [p for p in remote_dir.strip("/").split("/") if p]
    cur = ""
    for p in parts:
        cur += "/" + p
        try:
            ftp.cwd(cur)
        except ftplib.error_perm:
            ftp.mkd(cur)
            ftp.cwd(cur)


def upload_tree(host: str, port: int, local_root: Path, remote_root: str, only_nro: bool = False):
    ftp = ftplib.FTP()
    ftp.connect(host, port, timeout=15)
    ftp.login("anonymous", "")
    print(f"Connected to Switch FTP {host}:{port}")

    if only_nro:
        files = [
            local_root / "25ToLifeNX.nro",
            local_root / "25ToLifeNX.ini",
        ]
        files = [f for f in files if f.is_file()]
    else:
        files = sorted(p for p in local_root.rglob("*") if p.is_file())

    uploaded = 0
    skipped = 0
    for fpath in files:
        rel = fpath.relative_to(local_root).as_posix()
        rdir = remote_root.rstrip("/") + "/" + os.path.dirname(rel)
        rname = fpath.name
        ensure_remote_dir(ftp, rdir)

        local_size = fpath.stat().st_size
        need = True
        if not rname.endswith((".nro", ".ini", ".txt")):
            try:
                if ftp.size(rname) == local_size:
                    need = False
            except Exception:
                pass
        if not need:
            skipped += 1
            continue

        print(f"  STOR {rel} ({local_size} bytes)...")
        with fpath.open("rb") as fh:
            ftp.storbinary(f"STOR {rname}", fh, blocksize=262144)
        uploaded += 1

    ftp.quit()
    print(f"Done! Uploaded {uploaded} file(s), skipped {skipped} unchanged file(s).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--local", default=r"D:\Projetos Dev\25life-nx\switch\25ToLifeNX")
    ap.add_argument("--remote", default="/switch/25ToLifeNX")
    ap.add_argument("--only-nro", action="store_true")
    args = ap.parse_args()
    upload_tree(args.host, args.port, Path(args.local), args.remote, args.only_nro)
