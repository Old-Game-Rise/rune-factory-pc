# InflateDec (SWI 0x30) Call Sites (Task I3)

Total InflateDec calls found: **6**

## overlay_0.bin @ offset 0x0007243c

Context (20 bytes before, 22 bytes after):
```
00072428: 04 00 a0 e1 14 d0 8d e2 f0 4f bd e8 1e ff 2f e1
00072438: 6c df 3d 02 30 df 3d 02 20 df 3d 02 64 df 3d 02
00072448: 50 df 3d 02 54 df 3d 02 38 df
```

**Analysis**:
- Look for register setup before the SWI call (r0, r1, r2, r3)
- Identify source/destination pointers or file IDs
- Check for header parsing or size calculations

## overlay_0.bin @ offset 0x00072c04

Context (20 bytes before, 22 bytes after):
```
00072bf0: 10 df 3d 02 4c df 3d 02 14 df 3d 02 c8 df 3d 02
00072c00: bd 03 00 00 30 df 3d 02 14 78 2c 02 70 e5 3d 02
00072c10: 44 df 3d 02 40 df 3d 02 f0 40
```

**Analysis**:
- Look for register setup before the SWI call (r0, r1, r2, r3)
- Identify source/destination pointers or file IDs
- Check for header parsing or size calculations

## overlay_0.bin @ offset 0x00076938

Context (20 bytes before, 22 bytes after):
```
00076924: 0c 00 9f 05 00 40 90 05 04 00 a0 e1 10 40 bd e8
00076934: 1e ff 2f e1 30 df 3d 02 00 10 e0 e3 01 00 50 e1
00076944: 01 c0 a0 e3 0a 00 00 0a 2c 10
```

**Analysis**:
- Look for register setup before the SWI call (r0, r1, r2, r3)
- Identify source/destination pointers or file IDs
- Check for header parsing or size calculations

## overlay_0.bin @ offset 0x00077030

Context (20 bytes before, 22 bytes after):
```
0007701c: 54 df 3d 02 10 df 3d 02 6c df 3d 02 20 df 3d 02
0007702c: 24 df 3d 02 30 df 3d 02 c8 df 3d 02 14 78 2c 02
0007703c: 70 e5 3d 02 44 df 3d 02 00 40
```

**Analysis**:
- Look for register setup before the SWI call (r0, r1, r2, r3)
- Identify source/destination pointers or file IDs
- Check for header parsing or size calculations

## overlay_0.bin @ offset 0x000770f4

Context (20 bytes before, 22 bytes after):
```
000770e0: 1e ff 2f e1 40 f7 3d 02 4c f7 3d 02 54 df 3d 02
000770f0: 20 df 3d 02 30 df 3d 02 6c df 3d 02 30 40 2d e9
00077100: 04 d0 4d e2 44 01 9f e5 44 51
```

**Analysis**:
- Look for register setup before the SWI call (r0, r1, r2, r3)
- Identify source/destination pointers or file IDs
- Check for header parsing or size calculations

## overlay_0.bin @ offset 0x0007b764

Context (20 bytes before, 22 bytes after):
```
0007b750: 00 50 a0 e1 0c 40 95 e5 00 60 8d e2 06 00 a0 e1
0007b760: 05 10 a0 e1 30 df ff eb 00 10 9d e5 00 00 51 e3
0007b770: 09 00 a0 03 08 d0 8d 02 55 04
```

**Analysis**:
- Look for register setup before the SWI call (r0, r1, r2, r3)
- Identify source/destination pointers or file IDs
- Check for header parsing or size calculations

