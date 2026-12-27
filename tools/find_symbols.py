#!/usr/bin/env python3
"""Exact Python port of XboxXBE-Recomp's xbe_symbols matcher using Capstone + tomli.
Matches XDK 5849 signatures (signatures.toml) + .XTLID exports against a retail default.xbe
and generates port/config/game.toml.
"""
import argparse
import struct
import sys
from collections import defaultdict
import tomli
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_CALL, CS_GRP_JUMP, CS_GRP_RET
from capstone.x86 import X86_OP_IMM, X86_OP_MEM

K_MUL = 0x100000001B3
MASK64 = 0xFFFFFFFFFFFFFFFF
K_MASKED = 0x100


def is_addr(v: int) -> bool:
    return 0x10000 <= (v & 0xFFFFFFFF) < 0x4000000


class XbeImage:
    def __init__(self, path: str):
        self.data = open(path, "rb").read()
        self.base = struct.unpack_from("<I", self.data, 0x104)[0]
        self.cert_addr = struct.unpack_from("<I", self.data, 0x118)[0]
        self.num_sec = struct.unpack_from("<I", self.data, 0x11C)[0]
        self.sec_hdrs = struct.unpack_from("<I", self.data, 0x120)[0]
        self.entry = struct.unpack_from("<I", self.data, 0x128)[0] ^ 0xA8FC57AB
        cert_off = self.cert_addr - self.base
        self.title_id = struct.unpack_from("<I", self.data, cert_off + 8)[0]
        self.sections = []
        sec_off = self.sec_hdrs - self.base
        for i in range(self.num_sec):
            sflags, vaddr, vsize, raddr, rsize, sname_addr = struct.unpack_from("<IIIIII", self.data, sec_off + i * 56)
            soff = sname_addr - self.base
            end = self.data.index(b"\x00", soff)
            sname = self.data[soff:end].decode("latin1")
            self.sections.append((sname, vaddr, vsize, raddr, rsize, sflags))

    def exports(self):
        out = {}
        for sname, vaddr, vsize, raddr, rsize, _ in self.sections:
            if sname == ".XTLID":
                n = min(vsize, rsize)
                for o in range(0, n - 7, 8):
                    eid, addr = struct.unpack_from("<II", self.data, raddr + o)
                    out[eid] = addr
        return out


class CodeSec:
    def __init__(self, name: str, va: int, raw: bytes):
        self.name = name
        self.va = va
        self.b = raw
        n = len(raw)
        self.m = [0] * n
        self.start = bytearray(n)
        self.h = [0] * (n + 1)
        self.insns = {}  # offset -> (length, rel32_target_or_None, disp32_or_None, imm32_or_None)


class Matcher:
    def __init__(self, xbe_path: str, code_sections: list[str]):
        self.xbe = XbeImage(xbe_path)
        self.md = Cs(CS_ARCH_X86, CS_MODE_32)
        self.md.detail = True
        self.code: list[CodeSec] = []
        self.code_by_name = {}
        self.calls = set()
        self.pow_cache = [1]
        self._sweep(code_sections)

    def _pow(self, n: int) -> int:
        while len(self.pow_cache) <= n:
            self.pow_cache.append((self.pow_cache[-1] * K_MUL) & MASK64)
        return self.pow_cache[n]

    def code_at(self, va: int):
        for c in self.code:
            if c.va <= va < c.va + len(c.b):
                return c
        return None

    def _decode_one(self, c: CodeSec, o: int):
        chunk = c.b[o : o + 15]
        for insn in self.md.disasm(chunk, c.va + o, count=1):
            return insn
        return None

    def _sweep_insn(self, c: CodeSec, o: int) -> int:
        c.start[o] = 1
        if c.b[o] == 0:
            c.m[o] = 0
            return 1
        insn = self._decode_one(c, o)
        if insn is None:
            c.m[o] = c.b[o]
            return 1
        length = insn.size
        for i in range(length):
            c.m[o + i] = c.b[o + i]
            if i:
                c.start[o + i] = 0

        # Mask 32-bit addresses and rel32 targets (matching Zydis logic in xbe_symbols)
        disp_size = insn.disp_size
        disp_off = insn.disp_offset
        imm_size = insn.imm_size
        imm_off = insn.imm_offset

        rel32_target = None
        disp32_val = None
        imm32_val = None

        is_call = insn.group(CS_GRP_CALL)
        is_jmp = insn.group(CS_GRP_JUMP)

        if disp_size == 4 and disp_off > 0 and disp_off + 4 <= length:
            dval = struct.unpack_from("<I", c.b, o + disp_off)[0]
            disp32_val = dval
            if is_addr(dval):
                for i in range(4):
                    c.m[o + disp_off + i] = K_MASKED

        if imm_size == 4 and imm_off > 0 and imm_off + 4 <= length:
            ival = struct.unpack_from("<I", c.b, o + imm_off)[0]
            is_rel = (is_call or is_jmp) and len(insn.operands) >= 1 and insn.operands[0].type == X86_OP_IMM
            if is_rel:
                rel32_target = (c.va + o + length + struct.unpack_from("<i", c.b, o + imm_off)[0]) & 0xFFFFFFFF
                if is_call:
                    self.calls.add(rel32_target)
                for i in range(4):
                    c.m[o + imm_off + i] = K_MASKED
            else:
                imm32_val = ival
                if is_addr(ival):
                    for i in range(4):
                        c.m[o + imm_off + i] = K_MASKED

        c.insns[o] = (length, rel32_target, disp32_val, imm32_val)
        return length

    def _sweep(self, names: list[str]):
        name_set = set(names)
        for sname, vaddr, vsize, raddr, rsize, _ in self.xbe.sections:
            if sname not in name_set:
                continue
            n = min(vsize, rsize)
            raw = self.xbe.data[raddr : raddr + n]
            c = CodeSec(sname, vaddr, raw)
            # Fast bulk disassembly with Capstone
            o = 0
            while o < n:
                if raw[o] == 0:
                    c.start[o] = 1
                    c.m[o] = 0
                    o += 1
                    continue
                progressed = False
                for insn in self.md.disasm(raw[o : min(n, o + 65536)], vaddr + o):
                    off = insn.address - vaddr
                    if raw[off] == 0:
                        c.start[off] = 1
                        c.m[off] = 0
                        o = off + 1
                        progressed = True
                        break
                    self._record_insn(c, off, insn)
                    o = off + insn.size
                    progressed = True
                if not progressed:
                    c.start[o] = 1
                    c.m[o] = raw[o]
                    o += 1
            self.code.append(c)
            self.code_by_name[sname] = c

        # Follow call targets that linear sweep missed
        for va in list(self.calls):
            c = self.code_at(va)
            if c is None or c.start[va - c.va]:
                continue
            o = va - c.va
            while o < len(c.b):
                o += self._sweep_insn(c, o)
                if o < len(c.b) and c.start[o]:
                    break

        # Prefix hashes
        for c in self.code:
            h = c.h
            m = c.m
            acc = 0
            for i in range(len(m)):
                acc = (acc * K_MUL + m[i] + 1) & MASK64
                h[i + 1] = acc

    def _record_insn(self, c: CodeSec, o: int, insn):
        c.start[o] = 1
        length = insn.size
        b = c.b
        m = c.m
        for i in range(length):
            m[o + i] = b[o + i]
            if i:
                c.start[o + i] = 0
        disp_size = insn.disp_size
        disp_off = insn.disp_offset
        imm_size = insn.imm_size
        imm_off = insn.imm_offset
        rel32_target = None
        disp32_val = None
        imm32_val = None
        is_call = insn.group(CS_GRP_CALL)
        is_jmp = insn.group(CS_GRP_JUMP)
        if disp_size == 4 and disp_off > 0 and disp_off + 4 <= length:
            dval = struct.unpack_from("<I", b, o + disp_off)[0]
            disp32_val = dval
            if is_addr(dval):
                m[o + disp_off] = K_MASKED
                m[o + disp_off + 1] = K_MASKED
                m[o + disp_off + 2] = K_MASKED
                m[o + disp_off + 3] = K_MASKED
        if imm_size == 4 and imm_off > 0 and imm_off + 4 <= length:
            ival = struct.unpack_from("<I", b, o + imm_off)[0]
            is_rel = (is_call or is_jmp) and len(insn.operands) >= 1 and insn.operands[0].type == X86_OP_IMM
            if is_rel:
                rel32_target = (c.va + o + length + struct.unpack_from("<i", b, o + imm_off)[0]) & 0xFFFFFFFF
                if is_call:
                    self.calls.add(rel32_target)
                m[o + imm_off] = K_MASKED
                m[o + imm_off + 1] = K_MASKED
                m[o + imm_off + 2] = K_MASKED
                m[o + imm_off + 3] = K_MASKED
            else:
                imm32_val = ival
                if is_addr(ival):
                    m[o + imm_off] = K_MASKED
                    m[o + imm_off + 1] = K_MASKED
                    m[o + imm_off + 2] = K_MASKED
                    m[o + imm_off + 3] = K_MASKED
        c.insns[o] = (length, rel32_target, disp32_val, imm32_val)

    def hash_at(self, va: int, length: int):
        c = self.code_at(va)
        if c is None or length <= 0 or (va - c.va) + length > len(c.b):
            return None
        a = va - c.va
        return (c.h[a + length] - c.h[a] * self._pow(length)) & MASK64

    def walk_insns(self, va: int, length: int):
        c = self.code_at(va)
        if c is None:
            return
        o = va - c.va
        end = o + length
        idx = 0
        while o < end and o < len(c.b):
            info = c.insns.get(o)
            if info is None:
                ln = self._sweep_insn(c, o)
                info = c.insns.get(o, (ln, None, None, None))
            yield c.va + o, idx, info
            o += info[0]
            idx += 1

    def external_targets(self, va: int, length: int):
        out = []
        for p, _, info in self.walk_insns(va, length):
            t = info[1]
            if t is not None and (t < va or t >= va + length):
                out.append(t)
        return out

    def calls_match(self, va: int, sig: dict, deep: bool) -> bool:
        expected = sig.get("calls")
        if expected is None:
            return True
        actual = self.external_targets(va, sig["len"])
        if len(actual) != len(expected):
            return False
        for t, exp in zip(actual, expected):
            clen = exp[0]
            chash = int(exp[1], 0)
            if not clen:
                continue
            if self.hash_at(t, clen) != chash:
                return False
            if deep and len(exp) > 2:
                sub_sig = {"len": clen, "calls": exp[2]}
                if not self.calls_match(t, sub_sig, False):
                    return False
        return True

    def find_all(self, sig_dict: dict):
        by_sec_len = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        for name, sig in sig_dict.items():
            if sig.get("len", 0) > 0 and "hash" in sig:
                sec = sig.get("sec", "")
                by_sec_len[sec][sig["len"]][int(sig["hash"], 0)].append(name)

        hits = {name: [] for name in sig_dict}
        for c in self.code:
            merged = defaultdict(lambda: defaultdict(list))
            for sec_key in (c.name, ""):
                for ln, hmap in by_sec_len.get(sec_key, {}).items():
                    for hv, nlist in hmap.items():
                        merged[ln][hv].extend(nlist)
            if not merged:
                continue
            lens_pows = [(ln, self._pow(ln), merged[ln]) for ln in sorted(merged.keys())]
            n = len(c.b)
            h = c.h
            start = c.start
            cva = c.va
            for o in range(n):
                if not start[o]:
                    continue
                ho = h[o]
                for ln, pw, hmap in lens_pows:
                    if o + ln > n:
                        break
                    hv = (h[o + ln] - ho * pw) & MASK64
                    names = hmap.get(hv)
                    if not names:
                        continue
                    va = cva + o
                    for name in names:
                        if self.calls_match(va, sig_dict[name], False):
                            hits[name].append(va)

        # Deep refinement
        for name, sig in sig_dict.items():
            if len(hits[name]) > 1 or sig.get("deep", False):
                deep_hits = [va for va in hits[name] if self.calls_match(va, sig, True)]
                if deep_hits or sig.get("deep", False):
                    hits[name] = deep_hits

        return hits

    def operand_at(self, va: int, length: int, insn_idx: int, op_kind: str):
        for _, idx, info in self.walk_insns(va, length):
            if idx == insn_idx:
                return info[3] if op_kind == "imm" else info[2]
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xbe")
    ap.add_argument("sigs")
    ap.add_argument("--out", help="Write game.toml to this path")
    ap.add_argument("--compare", help="Compare against an existing game.toml")
    args = ap.parse_args()

    sigs_toml = tomli.load(open(args.sigs, "rb"))
    sym_sigs = sigs_toml.get("symbols", {})
    anc_sigs = sigs_toml.get("anchors", {})
    data_refs = sigs_toml.get("data", {})

    xbe_tmp = XbeImage(args.xbe)
    # Standard executable code sections
    code_secs = [s[0] for s in xbe_tmp.sections if s[0] in {".text", "D3D", "XONLINE", "XNET", "D3DX", "XGRPH", "DSOUND", "WMADEC", "XMV", "XPP", "BINK"}]
    print(f"Sweeping sections: {code_secs} ...")
    m = Matcher(args.xbe, code_secs)
    xtlid = m.xbe.exports()
    print(f"Loaded {len(xtlid)} .XTLID exports.")

    all_sigs = {}
    all_sigs.update(sym_sigs)
    all_sigs.update(anc_sigs)
    hits = m.find_all(all_sigs)

    resolved_syms = {}
    for name in sorted(sym_sigs.keys()):
        sig = sym_sigs[name]
        h = hits.get(name, [])
        cnt = sig.get("count", 1)
        nth = sig.get("nth", 0)
        va = 0
        if len(h) == cnt and nth < len(h):
            va = h[nth]
        elif len(h) == 1:
            va = h[0]
        elif sig.get("xtlid") and sig["xtlid"] in xtlid:
            va = xtlid[sig["xtlid"]]
        resolved_syms[name] = va

    resolved_ancs = {}
    for name, sig in anc_sigs.items():
        h = hits.get(name, [])
        resolved_ancs[name] = h[0] if len(h) == 1 else 0

    resolved_data = {}
    for name in sorted(data_refs.keys()):
        d = data_refs[name]
        va = 0
        fn_name = d.get("in")
        if fn_name:
            fn_va = resolved_syms.get(fn_name) or resolved_ancs.get(fn_name, 0)
            fn_len = (sym_sigs.get(fn_name) or anc_sigs.get(fn_name) or {}).get("len", 0)
            if fn_va and fn_len:
                val = m.operand_at(fn_va, fn_len, d["insn"], d.get("op", "disp"))
                if val:
                    va = val
        if not va and d.get("xtlid") and d["xtlid"] in xtlid:
            va = xtlid[d["xtlid"]]
        resolved_data[name] = va

    found_s = sum(1 for v in resolved_syms.values() if v)
    found_d = sum(1 for v in resolved_data.values() if v)
    print(f"Resolved symbols: {found_s}/{len(resolved_syms)} | Resolved data: {found_d}/{len(resolved_data)}")
    for k, v in resolved_data.items():
        print(f"  [data] {k:30s} = 0x{v:X}")

    if args.compare:
        ref = tomli.load(open(args.compare, "rb"))
        mismatches = 0
        for k, v in ref.get("symbols", {}).items():
            if k not in resolved_syms:
                continue
            got = resolved_syms[k]
            if got != v:
                print(f"  DIFF sym {k}: got=0x{got:X} ref=0x{v:X}")
                mismatches += 1
        for k, v in ref.get("data", {}).items():
            got = resolved_data.get(k, 0)
            if got != v:
                print(f"  DIFF data {k}: got=0x{got:X} ref=0x{v:X}")
                mismatches += 1
        print(f"Comparison against {args.compare}: {mismatches} diffs")

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("# Recompiler input for default.xbe (25 to Life, Original Xbox NTSC-U, XDK 5849)\n\n")
            f.write("[xbe]\n")
            f.write('path = "assets/default.xbe"\n')
            f.write(f"title = 0x{m.xbe.title_id:08X}\n")
            f.write(f"entry = 0x{m.xbe.entry:X}\n")
            f.write("xdk = 5849\n")
            f.write('out = "generated/game"\n')
            f.write("partitions = 128\n")
            cs_str = ", ".join(f'"{s}"' for s in code_secs)
            f.write(f"code_sections = [{cs_str}]\n\n")
            f.write("[functions]\n\n")
            f.write("[symbols]\n")
            for k in sorted(resolved_syms.keys()):
                v = resolved_syms[k]
                f.write(f"{k:52s} = {f'0x{v:X}' if v else '0'}\n")
            f.write("\n[data]\n")
            for k in sorted(resolved_data.keys()):
                v = resolved_data[k]
                f.write(f"{k:28s} = {f'0x{v:X}' if v else '0'}\n")
            f.write("\n[abi]\n")
        print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
