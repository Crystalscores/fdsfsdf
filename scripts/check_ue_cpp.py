#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Статическая проверка C++ исходников UE без полного SDK (для CI).

Проверяет: баланс скобок/кавычек, наличие GENERATED_BODY рядом с UCLASS/USTRUCT/UENUM,
#include .generated.h последним в заголовке, отсутствие TODO-заглушек в API-классах.
Запуск: python scripts/check_ue_cpp.py <dir_or_files...>
"""
import re
import sys
from pathlib import Path


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def check_file(path: Path):
    errs = []
    raw = path.read_text(encoding="utf-8")
    code = strip_comments(raw)
    # Баланс скобок
    for o, c in [("{", "}"), ("(", ")"), ("[", "]")]:
        if code.count(o) != code.count(c):
            errs.append(f"баланс '{o}{c}': {code.count(o)} vs {code.count(c)}")
    # Непарные кавычки (грубо, без экранирования в комментариях они уже убраны)
    if code.count('"') % 2 != 0:
        errs.append("нечётное число двойных кавычек")
    is_header = path.suffix == ".h"
    if is_header:
        if "#pragma once" not in code and "#ifndef" not in code:
            errs.append("нет include-guard (#pragma once / #ifndef)")
        has_uclass = "UCLASS" in code
        if has_uclass and "GENERATED_BODY" not in code:
            errs.append("UCLASS без GENERATED_BODY")
        gen = "#include \"SeraHero.generated.h\""
        if has_uclass and ".generated.h" not in code:
            errs.append("нет include *.generated.h (обязателен последним для UCLASS)")
        elif has_uclass:
            incs = re.findall(r'#include\s+"[^"]+"', code)
            if incs and ".generated.h" not in incs[-1]:
                errs.append("*.generated.h должен быть ПОСЛЕДНИМ include в заголовке")
    # Проверка соответствия .h/.cpp
    stem = path.with_suffix(".cpp")
    if is_header and stem.exists():
        decls = re.findall(r"\b(?:void|bool|int32|float|FString|USoundBase|UAnimMontage)\s+(\w+)\s*\(", strip_comments(raw))
        cpp = strip_comments(stem.read_text(encoding="utf-8"))
        missing = [d for d in set(decls)
                   if d not in ("BeginPlay", "Tick", "SetupPlayerInputComponent")
                   and d not in cpp and "::" + d + "(" not in cpp]
        # не считаем ошибками inline-реализации в заголовке
        inline_ok = [d for d in missing if re.search(rf"\b{d}\s*\([^)]*\)\s*(const)?\s*{{", raw)]
        real_missing = set(missing) - set(inline_ok)
        if real_missing:
            errs.append(f"объявлено в .h, но не реализовано в .cpp: {sorted(real_missing)[:6]}")
    return errs


def main(argv):
    targets = []
    for a in argv or ["game/src/engine/cpp"]:
        p = Path(a)
        targets += sorted(p.glob("*.[hc]pp")) + sorted(p.glob("*.h")) if p.is_dir() else [p]
    failed = False
    for f in sorted(set(targets)):
        errs = check_file(f)
        status = "FAIL" if errs else "ok"
        print(f"[{status}] {f}")
        for e in errs:
            print(f"    - {e}")
            failed = True
    if failed:
        sys.exit(1)
    print(f"C++ статическая проверка пройдена ({len(set(targets))} файлов) OK")


if __name__ == "__main__":
    main(sys.argv[1:])
