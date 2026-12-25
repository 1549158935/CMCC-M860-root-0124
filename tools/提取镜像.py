#!/usr/bin/env python3
# 从 CMCC-M860_01.24.00RPD_CN.00.zip 里提取刷机需要的镜像。
# 单遍流式读取，不生成 2.5 GB 的临时 .mbn。
# 用法：python 提取镜像.py <固件 zip 路径> <system输出目录> [其他镜像目录]
# 只需要 Python 3 标准库。需要约 4.5 GB 空闲空间（7 个镜像合计）。

import sys, os, zipfile, zlib

MBN_NAME = "MR2 Engineering Software Download Tool QCT_SP.mbn"
SYSTEM_ENTRY = b"Y012400RPD00.mbn"
SYSTEM_SIZE = 3589521632          # 内层 zip 里 system sparse 文件本身的大小

# 镜像名: (在 .mbn 里的偏移, 压缩长度, 解出长度)
STREAMS = {
    "vendor.img":   (0x7C93ED6C, 274425940, 701189860),
    "userdata.img": (0x900FC3B6, 104169,    99055048),
    "recovery.img": (0x90154862, 19031081,  19576108),
    "cache.img":    (0x9137AC8B, 20346,     19251660),
    "boot.img":     (0x917ED815, 12282172,  12825896),
    "oem.img":      (0x923A4151, 7095,      6402268),
}

CHUNK = 1 << 20


class Reader:
    """顺序读取，可跳过字节，可把多读的字节退回来；pos 是逻辑偏移。"""

    def __init__(self, f):
        self.f = f
        self.pos = 0
        self.pend = b""

    def _fill(self, n):
        while len(self.pend) < n:
            b = self.f.read(max(n - len(self.pend), CHUNK))
            if not b:
                break
            self.pend += b

    def peek(self, n):
        self._fill(n)
        return self.pend[:n]

    def read(self, n):
        self._fill(n)
        b = self.pend[:n]
        self.pend = self.pend[n:]
        self.pos += len(b)
        return b

    def unread(self, b):
        self.pend = b + self.pend
        self.pos -= len(b)

    def seek_to(self, target):
        if target < self.pos:
            raise RuntimeError(f"内部错误：位置回退 {self.pos} -> {target}")
        d = target - self.pos
        if d <= len(self.pend):
            self.pend = self.pend[d:]
            self.pos = target
            return
        d -= len(self.pend)
        self.pend = b""
        self.pos = target
        while d > 0:
            b = self.f.read(min(CHUNK, d))
            if not b:
                raise RuntimeError("文件提前结束")
            d -= len(b)


def find_system_start(rd):
    head = rd.peek(CHUNK)
    idx = head.find(b"PK\x03\x04")
    while idx != -1:
        if idx + 30 <= len(head):
            nlen = int.from_bytes(head[idx + 26:idx + 28], "little")
            elen = int.from_bytes(head[idx + 28:idx + 30], "little")
            if head[idx + 30:idx + 30 + nlen] == SYSTEM_ENTRY:
                return idx + 30 + nlen + elen
        idx = head.find(b"PK\x03\x04", idx + 1)
    raise RuntimeError("在 .mbn 开头找不到 system 的 zip 条目")


def extract_system(rd, out_path, size):
    print(f"system.img: 解出 {size} 字节（最慢的一步）...", flush=True)
    data_start = find_system_start(rd)
    rd.seek_to(data_start)
    d = zlib.decompressobj(-15)
    total = 0
    with open(out_path, "wb") as o:
        while not d.eof:
            buf = rd.read(CHUNK)
            if not buf:
                raise RuntimeError("system 压缩流提前结束")
            out = d.decompress(buf)
            o.write(out)
            total += len(out)
            if d.eof and d.unused_data:
                rd.unread(d.unused_data)
    if total != size:
        raise RuntimeError(f"system.img 长度不对：期望 {size}，实际 {total}")


def extract_zlib_stream(rd, out_path, off, csize, usize):
    print(f"{os.path.basename(out_path)}: 偏移 {hex(off)}，压缩 {csize} -> 解出 {usize}", flush=True)
    rd.seek_to(off)
    d = zlib.decompressobj()
    remaining = csize
    total = 0
    with open(out_path, "wb") as o:
        while remaining > 0:
            buf = rd.read(min(CHUNK, remaining))
            if not buf:
                raise RuntimeError("文件提前结束")
            remaining -= len(buf)
            out = d.decompress(buf)
            o.write(out)
            total += len(out)
        out = d.flush()
        o.write(out)
        total += len(out)
    if not d.eof:
        raise RuntimeError(f"{os.path.basename(out_path)} 压缩流没有正常结束")
    if total != usize:
        raise RuntimeError(f"{os.path.basename(out_path)} 长度不对：期望 {usize}，实际 {total}")


def extract(src_path, out_dir, other_dir=None):
    other_dir = other_dir or out_dir
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(other_dir, exist_ok=True)
    with zipfile.ZipFile(src_path) as z:
        if MBN_NAME not in z.namelist():
            raise RuntimeError(f"zip 里找不到 {MBN_NAME}")
        with z.open(MBN_NAME) as f:
            rd = Reader(f)
            extract_system(rd, os.path.join(out_dir, "system.img"), SYSTEM_SIZE)
            for name, (off, csize, usize) in STREAMS.items():
                extract_zlib_stream(rd, os.path.join(other_dir, name), off, csize, usize)
    print("完成。system.img：", os.path.abspath(out_dir))
    print("其他 6 个镜像：", os.path.abspath(other_dir))


def main():
    if len(sys.argv) not in (3, 4):
        print("用法: python 提取镜像.py <固件 zip 路径> <system.img 输出目录> [其他镜像输出目录]")
        sys.exit(1)
    extract(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) == 4 else None)


if __name__ == "__main__":
    main()
