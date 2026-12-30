#!/usr/bin/env python3
"""Irodori-TTS ローカル音声の小さなラッパー。

外部サービスのアカウントも API キーも不要。irodori-cpu を呼び出して
手元の環境で音声を生成する。ネットワーク通信はしない
（irodori-cpu 本体のモデル取得を除く）。

使い方:
    python3 scripts/irodori.py check
    python3 scripts/irodori.py voice --reference REF.wav --out NAME.voice.gguf
    python3 scripts/irodori.py tts --text "主人、私は小雲です。" \
        --voice NAME.voice.gguf --out audition.wav
    python3 scripts/irodori.py tts --text-file script.txt \
        --voice NAME.voice.gguf --out scene.mp3 --speed 1.1

irodori-cpu の場所は --bin、環境変数 IRODORI_CPU_BIN、PATH、
~/.local/bin/irodori-cpu の順に探す。
"""
import argparse
import os
import shutil
import subprocess
import sys


def find_bin(explicit=None):
    candidates = [
        explicit,
        os.environ.get("IRODORI_CPU_BIN"),
        shutil.which("irodori-cpu"),
        os.path.expanduser("~/.local/bin/irodori-cpu"),
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def run(cmd, dry_run=False):
    print("+", " ".join(cmd), file=sys.stderr)
    if dry_run:
        return 0
    return subprocess.call(cmd)


def require_bin(args):
    binary = find_bin(getattr(args, "bin", None))
    if not binary:
        sys.exit(
            "irodori-cpu が見つかりません。導入するか、--bin か "
            "環境変数 IRODORI_CPU_BIN で場所を指定してください。"
        )
    return binary


def cmd_check(args):
    binary = find_bin(args.bin)
    if not binary:
        print("irodori-cpu: 見つかりません（未設定として扱ってください）")
        return 1
    print(f"irodori-cpu: {binary}")
    return run([binary, "--version"], dry_run=args.dry_run)


def cmd_voice(args):
    binary = require_bin(args)
    if not args.dry_run and not os.path.isfile(args.reference):
        sys.exit(f"参照音声がありません: {args.reference}")
    if not args.dry_run and os.path.exists(args.out) and not args.force:
        sys.exit(
            f"出力先が既にあります: {args.out}"
            "（確定した声ファイルは上書きしません。別名にするか --force）"
        )
    cmd = [binary, "voice"]
    if args.model:
        cmd += ["--model", args.model]
    cmd += [args.reference, args.out]
    return run(cmd, dry_run=args.dry_run)


def cmd_tts(args):
    binary = require_bin(args)
    if args.text_file:
        with open(args.text_file, encoding="utf-8") as fh:
            text = fh.read().strip()
    else:
        text = (args.text or "").strip()
    if not text:
        sys.exit("読み上げるテキストが空です（--text か --text-file）")
    if args.voice and not args.dry_run and not os.path.isfile(args.voice):
        sys.exit(f"声ファイルがありません: {args.voice}")

    want_mp3 = args.out.lower().endswith(".mp3")
    wav_out = args.out[:-4] + ".wav" if want_mp3 else args.out

    cmd = [binary, "say", args.model, "--text", text, "-o", wav_out]
    if args.voice:
        cmd += ["--voice", args.voice]
    if args.speed is not None:
        cmd += ["--speed", str(args.speed)]
    if args.seed is not None:
        cmd += ["--seed", str(args.seed)]
    if args.instructions:
        cmd += ["--instructions", args.instructions]
    if args.threads is not None:
        cmd += ["--threads", str(args.threads)]

    rc = run(cmd, dry_run=args.dry_run)
    if rc != 0 or args.dry_run:
        return rc
    if not os.path.isfile(wav_out) or os.path.getsize(wav_out) == 0:
        sys.exit(f"生成に失敗したようです（出力なし）: {wav_out}")

    if want_mp3:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            print(
                f"ffmpeg がないため MP3 に変換できません。wav を使ってください: {wav_out}",
                file=sys.stderr,
            )
            return 1
        rc = run(
            [ffmpeg, "-y", "-i", wav_out, "-codec:a", "libmp3lame", "-q:a", "2", args.out]
        )
        if rc == 0:
            os.remove(wav_out)
            print(args.out)
        return rc

    print(wav_out)
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Irodori-TTS（irodori-cpu）ローカル音声ラッパー。アカウントも API キーも不要。"
    )
    parser.add_argument("--bin", help="irodori-cpu のパス（既定: PATH か ~/.local/bin）")
    parser.add_argument(
        "--dry-run", action="store_true", help="実行せず、組み立てたコマンドだけ表示する"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check", help="irodori-cpu の場所と版を確認する")

    p_voice = sub.add_parser("voice", help="参照 wav から声ファイル（.voice.gguf）を作る")
    p_voice.add_argument("--reference", required=True, help="参照音声 wav（出所と許諾を確認済みのもの）")
    p_voice.add_argument("--out", required=True, help="出力する声ファイル（例: name.voice.gguf）")
    p_voice.add_argument("--model", help="モデル名（任意）")
    p_voice.add_argument("--force", action="store_true", help="既存の出力先を上書きする")

    p_tts = sub.add_parser("tts", help="固定声で音声を生成する")
    p_tts.add_argument("--text", help="読み上げるテキスト")
    p_tts.add_argument("--text-file", help="読み上げるテキストのファイル（UTF-8）")
    p_tts.add_argument("--voice", help="声ファイル（.voice.gguf）")
    p_tts.add_argument("--out", required=True, help="出力先（.wav、または .mp3 で MP3 変換）")
    p_tts.add_argument("--model", default="irodori-tts-v5-mf", help="モデル名（既定: irodori-tts-v5-mf）")
    p_tts.add_argument("--speed", type=float, help="速度（0.25〜4）")
    p_tts.add_argument("--seed", type=int, help="シード（別テイク用）")
    p_tts.add_argument("--instructions", help="話し方の指示（例: 明るく元気な話し方）")
    p_tts.add_argument("--threads", type=int, help="スレッド数")

    args = parser.parse_args()
    handlers = {"check": cmd_check, "voice": cmd_voice, "tts": cmd_tts}
    sys.exit(handlers[args.command](args))


if __name__ == "__main__":
    main()
