import gzip, struct, io, os, sys

BASE = r"G:\WBandZcode\2026-12-03-14-16-08"
TWRP = os.path.join(BASE, "twrp", "twrp340.img")
STOCK = os.path.join(BASE, "backup", "bk", "recovery.bin")
OUT = os.path.join(BASE, "twrp", "recovery_twrp_port.img")

DEV = "/dev/block/platform/mtk-msdc.0/by-name"

FSTAB = f"""# TWRP fstab for Meitu T8s (MP1701, mt6797)
/system       ext4    {DEV}/system      flags=display="System"
/data         ext4    {DEV}/userdata    flags=display="Data";wipeingui;wipeduringfactoryreset
/cache        ext4    {DEV}/cache       flags=display="Cache";wipeingui;wipeduringfactoryreset
/boot         emmc    {DEV}/boot        flags=display="Boot";backup=1
/recovery     emmc    {DEV}/recovery    flags=display="Recovery";backup=1
/logo         emmc    {DEV}/logo        flags=display="Logo";backup=1
/nvram        emmc    {DEV}/nvram       flags=display="NVRAM";backup=1
/nvdata       ext4    {DEV}/nvdata      flags=display="NVData";backup=1
/protect_f    ext4    {DEV}/protect1    flags=display="Protect_F";backup=1
/protect_s    ext4    {DEV}/protect2    flags=display="Protect_S";backup=1
/persistent   emmc    {DEV}/frp         flags=display="FRP";backup=1
/metadata     emmc    {DEV}/metadata    flags=display="Metadata";backup=1
/meitu        ext4    {DEV}/meitu_info  flags=display="MeituInfo";backup=1
/usb_otg      auto    /dev/block/sda1 /dev/block/sda flags=display="USB-OTG";storage;wipeingui;removable
"""


def read_img(path):
    b = open(path, "rb").read()
    ks, kaddr, rs, raddr, ss, saddr, tags, page = struct.unpack_from("<8I", b, 8)
    cmd = b[0x40:0x40 + 512].split(b"\x00")[0]
    koff = page
    kernel = b[koff:koff + ks]
    roff = koff + (ks + page - 1) // page * page
    ramdisk = b[roff:roff + rs]
    return dict(raw=b, ks=ks, kaddr=kaddr, raddr=raddr, tags=tags, page=page,
                cmd=cmd, kernel=kernel, ramdisk=ramdisk)


def parse_cpio(data):
    entries = []
    p = 0
    while p + 110 <= len(data):
        if data[p:p + 6] != b"070701":
            break
        def h(i):
            return int(data[p + 6 + 8 * i:p + 6 + 8 * i + 8], 16)
        ino, mode, uid, gid, nlink, mtime, size = h(0), h(1), h(2), h(3), h(4), h(5), h(6)
        devmaj, devmin, rdevmaj, rdevmin = h(7), h(8), h(9), h(10)
        nlen = h(11)
        name = data[p + 110:p + 110 + nlen - 1].decode("latin1")
        ds = (p + 110 + nlen + 3) & ~3
        blob = data[ds:ds + size]
        entries.append(dict(name=name, mode=mode, uid=uid, gid=gid, nlink=nlink,
                            mtime=mtime, size=size, data=blob))
        p = (ds + size + 3) & ~3
        if name == "TRAILER!!!":
            break
    return entries


def write_cpio(entries):
    out = io.BytesIO()
    ino = 1
    for e in entries:
        name = e["name"].encode("latin1") + b"\x00"
        data = e["data"]
        fields = [ino, e["mode"], e["uid"], e["gid"], e["nlink"], e["mtime"],
                  len(data), 0, 0, 0, 0, len(name), 0]
        out.write(b"070701" + b"".join(b"%08X" % f for f in fields))
        out.write(name)
        pad = (-(110 + len(name))) % 4
        out.write(b"\x00" * pad)
        out.write(data)
        out.write(b"\x00" * ((-len(data)) % 4))
        ino += 1
    # trailer
    name = b"TRAILER!!!\x00"
    fields = [ino, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(name), 0]
    out.write(b"070701" + b"".join(b"%08X" % f for f in fields))
    out.write(name)
    out.write(b"\x00" * ((-(110 + len(name))) % 4))
    return out.getvalue()


def main():
    tw = read_img(TWRP)
    st = read_img(STOCK)
    entries = parse_cpio(gzip.decompress(tw["ramdisk"]))
    print("tWRP ramdisk 条目:", len(entries))

    # 我们的 MTK USB 配置，改名到 mt6797
    stock_rd = parse_cpio(gzip.decompress(st["ramdisk"]))
    mtk_rc = next(e for e in stock_rd if e["name"].lstrip("./") == "init.recovery.mt6797.rc")

    PROPS = {
        "ro.product.brand=Xiaomi": "ro.product.brand=Meitu",
        "ro.product.board=mt6795": "ro.product.board=mt6797",
        "ro.product.manufacturer=Xiaomi": "ro.product.manufacturer=Meitu",
        "ro.product.model=Redmi Note 3": "ro.product.model=MeiTu T8s",
        "ro.product.name=omni_hennessy": "ro.product.name=omni_T8s",
        "ro.product.device=hennessy": "ro.product.device=VictoriaS",
        "ro.build.product=hennessy": "ro.build.product=VictoriaS",
        "ro.product.name=omni_hennessy": "ro.product.name=omni_T8s",
        "ro.build.display.id=omni_hennessy-eng 5.1.1 LYZ28N 16 test-keys": "ro.build.display.id=omni_T8s-eng 5.1.1 LYZ28N 16 test-keys",
        "ro.build.fingerprint=Xiaomi/omni_hennessy/hennessy:5.1.1/LYZ28N/16:eng/test-keys": "ro.build.fingerprint=Meitu/omni_T8s/VictoriaS:5.1.1/LYZ28N/16:eng/test-keys",
    }
    TITLE = "3.4.0 For MeiTu T8s By YUER."

    changed = []
    for e in entries:
        n = e["name"].lstrip("./")
        if n == "etc/recovery.fstab":
            e["data"] = FSTAB.encode()
            e["size"] = len(e["data"])
            changed.append("fstab")
        elif n == "default.prop":
            t = e["data"].decode("utf-8")
            for a, b in PROPS.items():
                t = t.replace(a, b)
            e["data"] = t.encode()
            e["size"] = len(e["data"])
            changed.append("default.prop")
        elif n in ("twres/ui.xml", "twres/portrait.xml"):
            t = e["data"].decode("utf-8")
            t = t.replace("<text>%tw_version%</text>", "<text>%s</text>" % TITLE)
            e["data"] = t.encode()
            e["size"] = len(e["data"])
            changed.append(n)
    # 去掉 mt6795 的 rc，加入 mt6797 的
    before = len(entries)
    entries = [e for e in entries if e["name"].lstrip("./") != "init.recovery.mt6795.rc"]
    new = dict(mtk_rc)
    new["name"] = "init.recovery.mt6797.rc"
    new["mode"] = 0o100644
    entries.insert(0, new)
    print("删除 mt6795 rc:", before - len(entries))

    for extra, src in ():
        data = open(src, "rb").read()
        entries.append(dict(name=extra, mode=0o100644, uid=0, gid=0, nlink=1,
                            mtime=0, size=len(data), data=data))
        print("  追加", extra, len(data))

    new_cpio = write_cpio(entries)
    new_gz = gzip.compress(new_cpio, 6)
    print("新 ramdisk: cpio=%d gz=%d (原 gz=%d)" % (len(new_cpio), len(new_gz), len(tw["ramdisk"])))

    # 用原厂 recovery 的头部参数，换内核 + 新 ramdisk + 改 cmdline
    hdr = bytearray(st["raw"][:st["page"]])
    cmdline = b"bootopt=64S3,32N2,64N2 buildvariant=user androidboot.hardware=mt6797 androidboot.selinux=permissive"
    struct.pack_into("<I", hdr, 16, len(new_gz))          # ramdisk_size
    hdr[0x40:0x40 + 512] = cmdline.ljust(512, b"\x00")
    # 重算 id 字段（8 字节，可置零）
    hdr[0x240:0x240 + 8] = b"\x00" * 8

    page = st["page"]
    kernel = st["kernel"]
    body = bytearray()
    body += kernel
    body += b"\x00" * ((-len(kernel)) % page)
    body += new_gz
    body += b"\x00" * ((-len(new_gz)) % page)

    img = bytes(hdr) + bytes(body)
    part = 16 * 1024 * 1024
    if len(img) > part:
        print("!! 超过分区大小:", len(img)); return
    img = img + b"\x00" * (part - len(img))
    open(OUT, "wb").write(img)
    print("输出:", OUT, len(img), "字节")
    print("kernel:", len(kernel), " ramdisk_gz:", len(new_gz))


if __name__ == "__main__":
    main()
