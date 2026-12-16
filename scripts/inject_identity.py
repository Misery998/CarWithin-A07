#!/usr/bin/env python3
"""把官方 CarWithin IPA 里的 MFi 身份资源注入云编译产出的未签名 IPA。

用法:
    python inject_identity.py <未签名ipa> <身份目录> [输出ipa]

身份目录需包含 certificate.p7b、leaf.cer、private.x963。
注入只改动 Payload/TDSCarKit.app/ 的打包内容，不签名；之后用 Sideloadly 等工具签名安装。
"""
import sys
import zipfile
from pathlib import Path

IDENTITY_FILES = ("certificate.p7b", "leaf.cer", "private.x963")
APP_PREFIX = "Payload/TDSCarKit.app/"


def main() -> int:
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        return 2
    src = Path(sys.argv[1]).resolve()
    ident_dir = Path(sys.argv[2]).resolve()
    out = Path(sys.argv[3]).resolve() if len(sys.argv) == 4 else src.with_name(src.stem + "-a07.ipa")

    missing = [f for f in IDENTITY_FILES if not (ident_dir / f).is_file()]
    if missing:
        print(f"身份目录缺少文件: {', '.join(missing)} ({ident_dir})")
        return 1
    if not src.is_file():
        print(f"找不到 IPA: {src}")
        return 1
    if out == src:
        print("输出路径不能与输入相同")
        return 1

    with zipfile.ZipFile(src) as zin:
        names = zin.namelist()
        app_entries = [n for n in names if n.startswith(APP_PREFIX) and n.count("/") == 2 and not n.endswith("/")]
        if not any(n.endswith("/TDSCarKit") for n in app_entries):
            print("这个 IPA 里没有 Payload/TDSCarKit.app/TDSCarKit，可能不是本工程构建产物")
            return 1
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename in [APP_PREFIX + f for f in IDENTITY_FILES]:
                    continue  # 已存在则替换为本地版本
                data = zin.read(item.filename)
                info = zipfile.ZipInfo(item.filename, date_time=item.date_time)
                info.external_attr = item.external_attr
                info.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(info, data)
            for f in IDENTITY_FILES:
                zout.write(ident_dir / f, APP_PREFIX + f)

    print(f"已注入 MFi 身份: {out}")
    print(f"大小: {out.stat().st_size} 字节")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
