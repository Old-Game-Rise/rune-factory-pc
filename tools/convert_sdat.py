#!/usr/bin/env python3
"""Convert DS SDAT audio to WAV for the PC port (Task L8).

Parses res/sound_data.sdat (Nintendo SDAT) and converts:
  - STRM streams (IMA-ADPCM) -> WAV  (used for SFX/voices in RF1)
  - SWAR samples (IMA-ADPCM) -> WAV  (instrument samples for BGM)
  - SSEQ sequences -> text dump (MIDI-like; full SSEQ->MIDI is out of scope)

SDAT facts verified against the file (see analysis/reports/audio_format.md):
  - Header: ID/BO/ver/total/hdrsize/nblocks + 4 block pairs (SYMB/INFO/FAT/FILE).
  - FAT entries are 16 bytes (offset u32, size u32, 8 zero bytes); offsets are
    ABSOLUTE from SDAT+0 (verified: FAT[0].off=0x8100 -> "SSEQ" magic).
  - STRM: HEAD block (type/ch/rate/samples/block fields) + DATA block.
  - SWAR: sample blocks (type u8, loop u8, rate u16, time u16, loopoff u16,
    soundlen u32 in 4-byte units) + IMA-ADPCM data with 4-byte block header.

IMA-ADPCM decode: standard 4-bit adaptive PCM, per-block predictor/step reset
from the 4-byte block header ([samples u16][predictor i16]; samples field is
often 0 and the sound length governs).

Usage:
  python3 tools/convert_sdat.py                 # convert all STRM + SWAR to WAV
  python3 tools/convert_sdat.py --sseq          # also dump SSEQ event text
  python3 tools/convert_sdat.py --list          # list contents without converting

Output goes to converted/audio/<name>.wav (never touches extracted/ or roms/).
"""
import os
import struct
import sys
import wave

SDAT_PATH = "extracted/fs/res/sound_data.sdat"
OUT_DIR = "converted/audio"


def load_sdat(path):
    data = open(path, "rb").read()
    assert data[:4] == b"SDAT", "not an SDAT file"
    bo, ver = struct.unpack_from("<HH", data, 4)
    assert bo == 0xFEFF, f"unexpected byte order {bo:#x}"
    total, hsz, nblocks = struct.unpack_from("<IIH", data, 8)
    sym_off, sym_sz, info_off, info_sz, fat_off, fat_sz, file_off, file_sz = \
        struct.unpack_from("<IIIIIIII", data, 0x10)
    assert data[sym_off:sym_off + 4] == b"SYMB"
    assert data[info_off:info_off + 4] == b"INFO"
    assert data[fat_off:fat_off + 4] == b"FAT "
    assert data[file_off:file_off + 4] == b"FILE"
    return data


def parse_sdat(data):
    """Return (symb, info, fat) dicts of lists/entries."""
    sym_off, sym_sz, info_off, info_sz, fat_off, fat_sz, file_off, file_sz = \
        struct.unpack_from("<IIIIIIII", data, 0x10)
    names = ["SSEQ", "SSAR", "BANK", "SWAR", "Player", "Group", "Player2", "STRM"]

    # SYMB name lists
    symb = {}
    for i, nm in enumerate(names):
        off = struct.unpack_from("<I", data, sym_off + 8 + i * 4)[0]
        if not off:
            continue
        n = struct.unpack_from("<I", data, sym_off + off)[0]
        items = []
        for j in range(n):
            no = struct.unpack_from("<I", data, sym_off + off + 4 + j * 4)[0]
            s = data[sym_off + no:data.index(b"\0", sym_off + no)]
            items.append(s.decode("ascii", "replace"))
        symb[nm] = items

    # INFO lists (entries are offsets from INFO+0)
    info = {}
    for i, nm in enumerate(names):
        off = struct.unpack_from("<I", data, info_off + 8 + i * 4)[0]
        if not off:
            continue
        n = struct.unpack_from("<I", data, info_off + off)[0]
        entries = []
        for j in range(n):
            eo = struct.unpack_from("<I", data, info_off + off + 4 + j * 4)[0]
            entries.append(info_off + eo)
        info[nm] = entries

    # FAT: 16-byte entries (offset u32, size u32, 8 zero); offsets ABSOLUTE
    nfiles = struct.unpack_from("<I", data, fat_off + 8)[0]
    fat = []
    for i in range(nfiles):
        off, size = struct.unpack_from("<II", data, fat_off + 12 + i * 16)
        fat.append((off, size))
    return symb, info, fat


# --- IMA ADPCM ---
STEP_TABLE = [
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45,
    50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307,
    337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707,
    1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845,
    8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27085, 29794,
    32766, 36043, 39647, 43600, 47961, 52757, 58033, 63836, 70220, 77242, 84966, 93463, 102809, 113090,
    124399, 136839, 150523, 165575, 182133, 200346, 220381, 242419, 266661, 293327, 322660, 354926,
    390418, 429460, 472406, 519647, 571611, 628772, 691649, 760814, 836896, 920585, 1012644, 1113908,
    1225299, 1347829, 1482612, 1630873, 1793960, 1973356, 2170692, 2387761, 2626537, 2889191, 3178110,
    3495921, 3845513, 4230064, 4653070, 5118377, 5630215, 6193236, 6812560, 7493816, 8243197, 9067517,
    9974269, 10971696, 12068866, 13275752, 14603327, 16063660, 17669966, 19436963, 21350659, 23635725,
    25999298, 28569228, 31366150, 34412765, 37734042, 41357446, 45313190, 49634509, 54357960, 59523756,
    65176132, 71360745, 78126820, 85532502, 93645752, 102530327, 112253360, 122852696, 134623966, 147602362,
    161932598, 177755858, 195225444, 214507988, 235767787, 259240566, 285164622, 313786085, 345364693,
    380221162, 418649279, 461014207, 507715627, 559217190, 616028909, 678731800, 747994980, 824494478,
    908943926, 999138265, 1107412811, 1218844539, 1342359130, 1478491611, 1628411339, 1793463084, 1975298381, 2175623332,
]


INDEX_TABLE = [-1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8]


def decode_ima_adpcm(block, predictor=0, step_index=0):
    """Decode one IMA-ADPCM block. Returns (samples, predictor, step_index)."""
    out = []
    for byte in block:
        for nibble in (byte & 0xF, (byte >> 4) & 0xF):
            step = STEP_TABLE[step_index]
            diff = step >> 3
            if nibble & 4:
                diff += step >> 2
            if nibble & 2:
                diff += step >> 1
            if nibble & 1:
                diff += step
            if nibble & 8:
                diff = -diff
            predictor += diff
            if predictor > 32767:
                predictor = 32767
            elif predictor < -32768:
                predictor = -32768
            out.append(predictor)
            step_index += INDEX_TABLE[nibble & 7]
            if step_index < 0:
                step_index = 0
            elif step_index > 88:
                step_index = 88
    return out, predictor, step_index


def decode_adpcm_stream(data, nsamples=None):
    """Decode a full ADPCM stream (4-byte header per block, per-block reset).

    If nsamples is given, stops after that many samples.
    """
    out = []
    i = 0
    n = len(data)
    while i + 4 <= n:
        # 4-byte block header: [samples u16][predictor i16]
        _samples_field, predictor = struct.unpack_from("<Hh", data, i)
        i += 4
        # Decode remaining bytes of this block. Block boundaries are not marked
        # in the stream, so decode until we hit the next header or end.
        # Heuristic: decode in chunks; the caller can pass nsamples to stop.
        chunk_start = i
        # Find end: if nsamples known, compute bytes needed.
        if nsamples is not None:
            remaining = nsamples - len(out)
            if remaining <= 0:
                break
            nbytes = (remaining + 1) // 2
            chunk = data[i:i + nbytes]
        else:
            chunk = data[i:]
        samples, predictor, step_index = decode_ima_adpcm(chunk, predictor)
        out.extend(samples)
        if nsamples is not None and len(out) >= nsamples:
            break
        i += len(chunk)
    return out[:nsamples] if nsamples else out


def write_wav(path, samples, rate):
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(rate)
    w.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    w.close()


def main():
    args = sys.argv[1:]
    do_list = "--list" in args
    do_sseq = "--sseq" in args

    data = load_sdat(SDAT_PATH)
    symb, info, fat = parse_sdat(data)

    os.makedirs(OUT_DIR, exist_ok=True)

    # --- STRM streams ---
    strm_names = symb.get("STRM", [])
    strm_info = info.get("STRM", [])
    print(f"STRM streams: {len(strm_names)}")
    converted = 0
    for i, name in enumerate(strm_names):
        if i >= len(strm_info):
            break
        eo = strm_info[i]
        fid, _unk, vol, pri, ply = struct.unpack_from("<HBHBB", data, eo)
        if fid >= len(fat):
            continue
        off, size = fat[fid]
        if not off:
            continue
        blob = data[off:off + size]
        if blob[:4] != b"STRM":
            continue
        # Parse HEAD block: block table starts at 0x10 (ID+size pairs);
        # HEAD content begins at 0x18.
        head_sz = struct.unpack_from("<I", blob, 0x14)[0]
        h = blob[0x18:0x18 + head_sz]
        typ, loop, ch, _unk = struct.unpack_from("<BBBB", h, 0)
        rate = struct.unpack_from("<H", h, 4)[0]
        nsamples = struct.unpack_from("<I", h, 12)[0]
        wave_off = struct.unpack_from("<I", h, 16)[0]
        nblk = struct.unpack_from("<I", h, 20)[0]
        blen = struct.unpack_from("<I", h, 24)[0]
        lblen = struct.unpack_from("<I", h, 32)[0]
        if typ != 2:
            print(f"  skip {name}: type={typ} (not ADPCM)")
            continue
        wave_data = blob[wave_off:]
        # STRM: multi-block ADPCM. Each block: 4-byte header [samples u16]
        # [predictor i16] + IMA data. Block lengths from HEAD (blen, last=lblen).
        samples = []
        pos = 0
        for blk in range(nblk):
            blk_len = blen if blk < nblk - 1 else lblen
            if pos + 4 > len(wave_data):
                break
            block = wave_data[pos:pos + blk_len]
            _s, predictor = struct.unpack_from("<Hh", block, 0)
            s, _p, _si = decode_ima_adpcm(block[4:], predictor)
            samples.extend(s)
            pos += blk_len
        samples = samples[:nsamples] if nsamples else samples
        out_path = os.path.join(OUT_DIR, f"{name}.wav")
        write_wav(out_path, samples, rate)
        converted += 1
        if not do_list and converted % 50 == 0:
            print(f"  converted {converted}")
    print(f"STRM converted: {converted}")

    # --- SWAR samples ---
    swar_names = symb.get("SWAR", [])
    swar_info = info.get("SWAR", [])
    print(f"SWAR archives: {len(swar_names)}")
    for i, name in enumerate(swar_names):
        if i >= len(swar_info):
            break
        eo = swar_info[i]
        fid, _unk = struct.unpack_from("<HH", data, eo)
        if fid >= len(fat):
            continue
        off, size = fat[fid]
        if not off:
            continue
        blob = data[off:off + size]
        if blob[:4] != b"SWAR":
            continue
        nswav = struct.unpack_from("<I", blob, 0x38)[0]
        offs = struct.unpack_from(f"<{nswav}I", blob, 0x3c)
        for j, o in enumerate(offs):
            wt, loopf = struct.unpack_from("<BB", blob, o)
            rate = struct.unpack_from("<H", blob, o + 2)[0]
            slen = struct.unpack_from("<I", blob, o + 8)[0]
            db = blob[o + 12:o + 12 + slen * 4]
            if wt == 2:
                # SWAR sample: 4-byte ADPCM header then IMA data; single block.
                samples, _p, _s = decode_ima_adpcm(db[4:])
            elif wt == 1:
                samples = list(struct.unpack_from(f"<{len(db)//2}h", db))
            elif wt == 0:
                samples = [(b - 128) * 256 for b in db]
            else:
                continue
            out_path = os.path.join(OUT_DIR, f"{name}_{j:03d}.wav")
            write_wav(out_path, samples, rate)
    print("SWAR converted")

    # --- SSEQ dump (optional) ---
    if do_sseq:
        seq_names = symb.get("SSEQ", [])
        seq_info = info.get("SSEQ", [])
        out = os.path.join(OUT_DIR, "sseq_dump.txt")
        with open(out, "w") as f:
            for i, name in enumerate(seq_names):
                if i >= len(seq_info):
                    break
                eo = seq_info[i]
                fid, _unk, bnk, vol, cpr, ppr, ply = struct.unpack_from("<HHHBBB", data, eo)
                if fid >= len(fat):
                    continue
                off, size = fat[fid]
                if not off:
                    continue
                blob = data[off:off + size]
                f.write(f"=== {name} (fid={fid} bnk={bnk} vol={vol}) size={size} ===\n")
                # SSEQ header: ID/BO/ver/total/hsz/nblocks + DATA block
                if blob[:4] != b"SSEQ":
                    f.write("  (not SSEQ)\n")
                    continue
                data_off, data_sz = struct.unpack_from("<II", blob, 0x10)
                f.write(f"  DATA off={data_off:#x} size={data_sz}\n")
                # Dump first 64 bytes of sequence data as hex
                seq_data = blob[data_off:data_off + min(data_sz, 256)]
                f.write("  hex: " + seq_data.hex() + "\n")
        print(f"SSEQ dump written to {out}")

    print(f"Done. Output in {OUT_DIR}/")


if __name__ == "__main__":
    main()