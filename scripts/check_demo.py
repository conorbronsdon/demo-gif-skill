#!/usr/bin/env python3
"""Inspect one local GIF and optionally verify its README embed and full decode."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from urllib.parse import unquote, urlsplit


def inspect_gif(stream):
    def read(size):
        data = stream.read(size)
        if len(data) != size:
            raise ValueError("truncated GIF at byte %d" % stream.tell())
        return data

    def byte():
        return read(1)[0]

    def table(flags):
        if flags & 128:
            read(3 * (2 << (flags & 7)))

    def blocks():
        while True:
            count = byte()
            if not count:
                break
            yield read(count)

    if read(6) not in (b"GIF87a", b"GIF89a"):
        raise ValueError("expected GIF87a or GIF89a")
    width, height, flags, _, _ = struct.unpack("<HHBBB", read(7))
    if not width or not height:
        raise ValueError("empty logical screen")
    table(flags)
    frames = duration = delay = zero_delay = 0
    loops = None
    while True:
        tag = byte()
        if tag == 0x3b:
            break
        if tag == 0x21:
            label = byte()
            parts = blocks()
            first = next(parts, b"")
            if label == 0xf9:
                if len(first) != 4 or next(parts, None) is not None:
                    raise ValueError("invalid graphic control block")
                delay = int.from_bytes(first[1:3], "little")
            elif label == 0xff and first in (b"NETSCAPE2.0", b"ANIMEXTS1.0"):
                data = next(parts, b"")
                if len(data) != 3 or data[0] != 1:
                    raise ValueError("invalid loop extension")
                loops = int.from_bytes(data[1:], "little")
            elif label == 0x01:
                delay = 0  # plain text consumes a pending graphic control block
            for _ in parts:
                pass
            continue
        if tag != 0x2c:
            raise ValueError("unexpected GIF block at byte %d" % (stream.tell() - 1))
        x, y, w, h, local = struct.unpack("<HHHHB", read(9))
        if not w or not h or x + w > width or y + h > height:
            raise ValueError("frame %d outside logical screen" % (frames + 1))
        table(local)
        if not (flags | local) & 128:
            raise ValueError("frame has no color table")
        if not 2 <= byte() <= 8:
            raise ValueError("invalid LZW minimum code size")
        if not sum(len(block) for block in blocks()):
            raise ValueError("empty image data")
        frames += 1
        duration += delay
        zero_delay += int(delay == 0)
        delay = 0
    if not frames:
        raise ValueError("GIF contains no image")
    if stream.read(1):
        raise ValueError("unexpected data after GIF trailer")
    return dict(width=width, height=height, frames=frames, seconds=duration / 100,
                zero_delay_frames=zero_delay, loop_extension=loops, bytes=stream.tell())


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.entries = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            attr = dict(attrs)
            self.entries.append((attr.get("src"), attr.get("alt")))


def embeds(readme, gif):
    parser = Images()
    fence = None
    lines = []
    for line in readme.read_text(encoding="utf-8-sig").splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{%d,}" % len(fence) + r"\s*", line):
                fence = None
            continue
        match = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if match:
            fence = match[1]
        else:
            lines.append(re.sub(r"(`+).*?\1", "", line))
    text = re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)
    parser.feed(text)
    parser.close()
    for alt, angled, dest in re.findall(
            r'''!\[([^\]]*)\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+["'][^"']*["'])?\s*\)''', text):
        parser.entries.append((angled or dest, alt))
    matches = []
    for src, alt in parser.entries:
        if not src or src.startswith("/"):
            continue
        url = urlsplit(src)
        if not url.scheme and not url.netloc and (readme.parent / unquote(url.path)).resolve() == gif:
            matches.append(bool(alt and alt.strip()))
    return matches


def check(gif, readme=None, decode=False):
    gif = gif.resolve()
    with gif.open("rb") as stream:
        report = inspect_gif(stream)
    issues, warnings = [], []
    if report["bytes"] >= 8_000_000:
        issues.append("GIF must be under 8,000,000 bytes")
    if report["frames"] < 2:
        issues.append("expected an animation with at least two frames")
    if not 10 <= report["seconds"] <= 25:
        warnings.append("encoded duration outside the suggested 10–25 seconds")
    if report["zero_delay_frames"]:
        warnings.append("zero-delay frames can play at different speeds across viewers")
    if report["loop_extension"] != 0:
        warnings.append("no infinite loop requested")
    if readme:
        matches = embeds(readme, gif)
        report["embeds"] = len(matches)
        if not matches:
            issues.append("no matching relative README image found")
        elif not all(matches):
            issues.append("a matching image lacks alt text")
    report["decode"] = "unchecked"
    if decode:
        proc = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                               "-f", "gif", "-ignore_loop", "1", "-i", str(gif),
                               "-f", "null", "-"], timeout=120)
        report["decode"] = "failed" if proc.returncode else "passed"
        if proc.returncode:
            issues.append("ffmpeg decode failed")
    return dict(report, issues=issues, warnings=warnings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gif", type=Path)
    parser.add_argument("--readme", type=Path)
    parser.add_argument("--decode", action="store_true", help="require ffmpeg and decode all frames")
    args = parser.parse_args()
    try:
        result = check(args.gif, args.readme, args.decode)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return int(bool(result["issues"]))


if __name__ == "__main__":
    sys.exit(main())
