#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
zwsp_obfuscate.py
零宽字符混淆工具（弱/强双混合极限火力版）
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import traceback
from pathlib import Path

# ===========================================================================
# 第一部分：基础配置与零宽字符定义
# ===========================================================================

ZWSP = "\u200b"
ZWNJ = "\u200c"
ZWJ  = "\u200d"
WJ   = "\u2060"
BOM  = "\ufeff"
MVS  = "\u180e"
FA   = "\u2061"
IT   = "\u2062"
IS   = "\u2063"
IP   = "\u2064"
VS = [chr(i) for i in range(0xFE00, 0xFE10)]
INVISIBLES = [ZWSP, ZWNJ, ZWJ, WJ, BOM, MVS, FA, IT, IS, IP] + VS

BIT0 = ZWSP
BIT1 = ZWNJ
SEP  = ZWJ
BITS_PER_CHAR = 16

JUNK_DIR = Path("junk_texts")
WEAK_DIR = JUNK_DIR / "weak"
STRONG_DIR = JUNK_DIR / "strong"


# ===========================================================================
# 第二部分：零宽字符基础混淆算法
# ===========================================================================

def encode_char(c: str, bits: int = BITS_PER_CHAR) -> str:
    code = ord(c)
    while code >= (1 << bits):
        bits += 8
    return "".join(BIT1 if (code >> i) & 1 else BIT0 for i in range(bits - 1, -1, -1))

def decode_char(seg: str) -> str:
    code = 0
    for ch in seg:
        code = (code << 1) | (1 if ch == BIT1 else 0)
    return chr(code)

def obf_bitencode(text: str) -> str:
    return SEP.join(encode_char(c) for c in text) + SEP

def deobf_bitencode(blob: str) -> str:
    return "".join(decode_char(s) for s in blob.split(SEP) if s)

def obf_intersperse(text: str, rng: random.Random, density: int = 3):
    out = []
    for c in text:
        n = rng.randint(1, density) if density > 1 else 1
        ins = "".join(rng.choice(INVISIBLES) for _ in range(n))
        out.append(c + ins)
    return "".join(out)

def deobf_intersperse(text: str) -> str:
    return "".join(c for c in text if c not in INVISIBLES)


# ===========================================================================
# 第三部分：垃圾文本读取与智能补足逻辑
# ===========================================================================

def load_junk_files(target_dir: Path) -> list:
    if not target_dir.exists() or not target_dir.is_dir():
        print(f"[!] 找不到文件夹 {target_dir.absolute()}，请先建立并放入 txt 文件。")
        return []

    txt_files = list(target_dir.glob("*.txt"))
    pool = []
    for f in txt_files:
        try:
            try:
                content = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                content = f.read_text(encoding="gbk", errors="ignore")
            
            clean = "".join(c for c in content if c not in INVISIBLES)
            clean = clean.replace("\n", "").replace("\r", "")
            
            if clean:
                pool.append({"name": f.name, "content": clean})
        except Exception as e:
            print(f"[-] 读取 {f.name} 失败: {e}")
            
    return pool


def get_junk_text(needed_length: int, pool: list, rng: random.Random) -> str:
    """
    【核心逻辑】：从垃圾池中提取指定长度的文本。
    如果抽中的文件字数不够，弹窗提示，并让用户选择怎么补足。
    """
    result = ""
    remaining = needed_length
    
    if not pool:
        return f"【系统提示：垃圾池为空，无法插入废话】" * (remaining // 10 + 1)

    while remaining > 0:
        file_obj = rng.choice(pool)
        content = file_obj["content"]
        
        if len(content) >= remaining:
            start = rng.randint(0, len(content) - remaining)
            result += content[start:start+remaining]
            break  # 够用，直接结束
        else:
            # 字数不够，弹窗
            print(f"\n" + "="*50)
            print(f"[!] 字数不足警告！")
            print(f"    需要提取: {remaining} 个字")
            print(f"    抽中文件《{file_obj['name']}》仅剩: {len(content)} 个字")
            print("="*50)
            
            while True:
                try:
                    choice = input("  [1] 我自己重新选一个文件\n  [2] 脚本自动再随机选一个补足\n请输入序号 [默认 2]: ").strip()
                except EOFError:
                    choice = "2" # 防止管道或Ctrl+D卡死

                if choice == "" or choice == "2":
                    result += content
                    remaining -= len(content)
                    print(f"[i] 已补入 {len(content)} 字，还需补入 {remaining} 字...")
                    break
                elif choice == "1":
                    print("\n--- 当前可用文件列表 ---")
                    for i, f in enumerate(pool):
                        print(f"  [{i}] {f['name']} (剩余字数: {len(f['content'])})")
                    
                    try:
                        idx_str = input("请输入文件序号: ").strip()
                    except EOFError:
                        idx_str = ""
                        
                    if idx_str.isdigit() and 0 <= int(idx_str) < len(pool):
                        file_obj = pool[int(idx_str)]
                        content = file_obj["content"]
                        
                        if len(content) >= remaining:
                            start = rng.randint(0, len(content) - remaining)
                            result += content[start:start+remaining]
                            remaining = 0
                            break
                        else:
                            result += content
                            remaining -= len(content)
                            print(f"[i] 该文件仍不够，已全部补入，还需补入 {remaining} 字...")
                            break
                    else:
                        print("[!] 序号输入错误，请重新输入。")
                else:
                    print("[!] 输入无效。")
                    
    return result


# ===========================================================================
# 第四部分：弱混合与强混合
# ===========================================================================

def apply_weak_mixed(text: str, total_intensity: int, pool: list, rng: random.Random) -> str:
    if not text or not pool or total_intensity <= 0:
        return text

    text_len = len(text)
    weights = [rng.random() for _ in range(text_len)]
    total_weight = sum(weights)
    
    insert_counts = [int((w / total_weight) * total_intensity) for w in weights]
    
    diff = total_intensity - sum(insert_counts)
    for _ in range(diff):
        insert_counts[rng.randint(0, text_len - 1)] += 1

    result = []
    for i, char in enumerate(text):
        result.append(char)
        if char in '\n\r':
            continue
            
        if insert_counts[i] > 0:
            junk = get_junk_text(insert_counts[i], pool, rng)
            result.append(junk)
            
    return "".join(result)


def apply_strong_mixed(text: str, per_char_intensity: int, pool: list, rng: random.Random) -> str:
    if not text or not pool or per_char_intensity <= 0:
        return text

    result = []
    for char in text:
        result.append(char)
        if char in '\n\r':
            continue
        
        junk = get_junk_text(per_char_intensity, pool, rng)
        result.append(junk)
        
    return "".join(result)


# ===========================================================================
# 第五部分：主调度与统计
# ===========================================================================

def stats(text: str, label: str) -> dict:
    total = len(text)
    zw = sum(1 for c in text if c in INVISIBLES)
    return {
        "label": label,
        "total_chars": total,
        "invisible_chars": zw,
        "visible_chars": total - zw,
        "invisible_ratio": round(zw / total, 4) if total else 0.0,
    }

def run_obfuscate(text: str, mode: str, seed: int, outdir: Path, 
                  density: int = 3, mix_type: str = "none", mixed_intensity: int = 100):
    rng = random.Random(seed)
    
    if mode == "bitencode":
        obf = obf_bitencode(text)
        deobf = deobf_bitencode(obf)
    else:
        obf = obf_intersperse(text, rng, density)
        deobf = deobf_intersperse(obf)

    reversible = (deobf == text)

    if mix_type == "weak":
        print(f"[i] 正在加载【弱文件夹】并打散插入 {mixed_intensity} 字废话...")
        pool = load_junk_files(WEAK_DIR)
        obf = apply_weak_mixed(obf, mixed_intensity, pool, rng)
        reversible = False
    elif mix_type == "strong":
        print(f"[i] 正在加载【强文件夹】并在每个字后插入 {mixed_intensity} 字废话...")
        pool = load_junk_files(STRONG_DIR)
        obf = apply_strong_mixed(obf, mixed_intensity, pool, rng)
        reversible = False

    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "obfuscated.txt", "w", encoding="utf-8") as f:
        f.write(obf)

    (outdir / "original.txt").write_text(text, encoding="utf-8")
    (outdir / "decoded.txt").write_text(deobf, encoding="utf-8")

    manifest = {
        "mode": mode,
        "seed": seed,
        "density": density if mode == "intersperse" else None,
        "mix_type": mix_type,
        "mixed_intensity": mixed_intensity if mix_type != "none" else None,
        "reversible": reversible,
        "stats": {
            "original": stats(text, "original"),
            "obfuscated": stats(obf, "obfuscated"),
        },
    }
    (outdir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return obf, manifest


# ===========================================================================
# 第六部分：交互界面
# ===========================================================================

def interactive(args) -> int:
    print("=" * 60)
    print("零宽字符混淆工具（弱/强双混合极限版）")
    print("=" * 60)

    print("请选择基础零宽混淆模式：")
    print("  [1] intersperse （高密度加塞，保留原文可读性）")
    print("  [2] bitencode   （纯零宽比特流，原文完全隐身）")
    mode = "intersperse"
    while True:
        choice = input("请输入序号 (1/2) [默认 1]: ").strip()
        if choice in ("", "1"):
            mode = "intersperse"
            break
        elif choice == "2":
            mode = "bitencode"
            break
        else:
            print("[!] 输入无效。")

    density = 3
    if mode == "intersperse":
        d_input = input("请输入零宽字符密度 (1-50) [默认 3]: ").strip()
        if d_input.isdigit():
            density = max(1, min(50, int(d_input)))

    print("-" * 60)
    print("是否开启【混合废话】模式？（加入人类可读的长篇大论干扰）")
    print("  [0] 不开启，只要零宽混淆")
    print("  [1] 弱混合（总共插入 X 个字，均匀打散）")
    print("  [2] 强混合（每个字后都插入 X 个字，极度暴力）")
    mix_type = "none"
    mixed_intensity = 100
    while True:
        choice = input("请选择 (0/1/2) [默认 0]: ").strip()
        if choice in ("", "0"):
            mix_type = "none"
            break
        elif choice == "1":
            mix_type = "weak"
            break
        elif choice == "2":
            mix_type = "strong"
            break
        else:
            print("[!] 输入无效。")

    if mix_type != "none":
        hint = "总共要插入的字数" if mix_type == "weak" else "每个字后要插入的字数"
        d_input = input(f"请输入废话插入强度（{hint}，建议 100-1000）[默认 100]: ").strip()
        if d_input.isdigit():
            mixed_intensity = max(1, int(d_input))
    print("-" * 60)

    print(f"已选择: 零宽[{mode}] + 混合[{mix_type}] (强度 {mixed_intensity})")
    print("请粘贴要混淆的文本，输入单独一行 END 结束")
    print("-" * 60)

    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip() == "END":
            break
        lines.append(line)

    text = "\n".join(lines)
    if not text:
        print("[!] 未输入任何文本。")
        return 1

    outdir = Path(args.outdir)
    obf, manifest = run_obfuscate(text, mode, args.seed, outdir, density, mix_type, mixed_intensity)

    print("\n[+] 混淆完成！")
    print("[!] 为防止控制台卡死，结果没有在此处打印。")
    print(f"[!] 请打开文件查看: {outdir.absolute() / 'obfuscated.txt'}")
    
    s = manifest["stats"]["obfuscated"]
    print(f"\n[+] 可逆性    : {manifest['reversible']} (混合模式下为 False)")
    print(f"[+] 输出总字数: {s['total_chars']} (原文字数: {manifest['stats']['original']['total_chars']})")
    
    # 增加强制暂停，防止窗口直接关闭
    input("\n按回车键退出...")
    return 0


# ===========================================================================
# 第七部分：主入口与全局防崩溃捕获
# ===========================================================================
def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="零宽字符混淆工具")
    p.add_argument("--text", help="直接输入文本")
    p.add_argument("--input", help="输入文本文件路径")
    p.add_argument("--mode", choices=["intersperse", "bitencode"], default="intersperse")
    p.add_argument("--density", type=int, default=3)
    p.add_argument("--mix-type", choices=["none", "weak", "strong"], default="none")
    p.add_argument("--mixed-intensity", type=int, default=100)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--outdir", default="zwsp_out")
    p.add_argument("--decode", metavar="FILE", help="解码文件")
    args = p.parse_args(argv)

    if args.decode:
        blob = Path(args.decode).read_text(encoding="utf-8")
        plain = deobf_bitencode(blob) if args.mode == "bitencode" else deobf_intersperse(blob)
        print(plain)
        return 0

    if args.input or args.text is not None:
        text = Path(args.input).read_text(encoding="utf-8") if args.input else args.text
        run_obfuscate(text, args.mode, args.seed, Path(args.outdir), 
                      args.density, args.mix_type, args.mixed_intensity)
        print(f"[+] 已保存至 {args.outdir}/obfuscated.txt")
        return 0

    return interactive(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print("\n" + "=" * 60)
        print("[X] 发生致命错误！")
        err_msg = traceback.format_exc()
        print(err_msg)
        
        with open("error.log", "w", encoding="utf-8") as f:
            f.write(err_msg)
        print("[i] 错误日志已保存至 error.log")
        print("=" * 60)
        input("按回车键退出...")