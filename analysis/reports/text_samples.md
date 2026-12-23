# Text Format & Samples (Task I4)

Rune Factory (U/English) text data decoded. Tool: `tools/decode_text.py`
(run from repo root; `--dump` prints all rfTxt strings).

## Encoding: UTF-8 (verified)

Evidence:
- **All 1099 rfTxt strings decode as valid UTF-8** (0 failures) across the 18
  `res/rfTxt*.bin` files.
- Multibyte sequences present and meaningful:
  - `e2 80 a6` = U+2026 "…" (ellipsis) — e.g. `Saving…`
  - `e2 80 99` = U+2019 "'" (right single quote) — e.g. `New Year's Day`,
    `I don't have any huts.`
  - `e3 83 bb` = U+30BB "・" (katakana middle dot) — name-entry palette
  - `ef bc 90..99` = U+FF10..U+FF19 "０".."９" (fullwidth digits) —
    name-entry character palette (`rfTxtNameEntryInput.bin`)
- The rfTxt `length` field is the **UTF-8 byte length**, not the character
  count: `Saving…` has len field = 9 (bytes) but 7 characters.

## Format 1: rfTxt string tables (VERIFIED)

Files: `res/rfTxt*.bin` (18 files, 1099 strings total).

Layout:
```
offset 0:  N x (u32 byte_len, u32 offset)   ; N = first_offset / 8
after:     UTF-8 string blob
```
- The first pair's `offset` equals the blob start; the pair table occupies
  `[0, first_offset)`, so `N = first_offset / 8`.
- Each string is `byte_len` bytes at file `offset`, decoded as UTF-8.
- `byte_len == 0` entries are empty terminators/padding (e.g.
  `rfTxtNameEntryDef.bin` has 2 trailing zero-length entries).

String counts per file: Calendar 6, CardError 4, Chat 42, ItemShop 2,
LoadMsg 17, MenuFarm 8, MonsterAbility 11, MonsterKind 65, NPCName 28,
NameEntry 4, NameEntryDef 68, NameEntryInput 234, SavePointName 17,
Schedule 240, StaffRoll 239, Synthesis 8, Talk 83, Wifi 23.

## Format 2: txt/event.bin — compiled event script (text VERIFIED, layout HYPOTHESIS)

`txt/event.bin` (588,548 B) is the only file in `txt/`. It is a **compiled
event/script binary**, not a plain string table:
- Embedded **UTF-8 text runs** separated by control bytes (`0x03` appears as a
  string terminator; `0xf7` and others as inline codes).
- Interleaved u16/u32 ID tables (e.g. a repeating `0e 00 43 00 00 …` sequence
  of incrementing ids).
- The whole file is **not** valid UTF-8 (binary tables/headers), but its text
  regions are: 17,906 UTF-8 text runs (>=6 chars) extracted, 5,855 of them
  complete-looking lines.
- Full record/opcode layout is **HYPOTHESIS** — not yet reverse-engineered
  (candidate follow-up: locate the event-script interpreter in arm9/overlays).

### Readable decoded lines from txt/event.bin (>=20 required)

```
Time to go to bed.
I guess I should work a bit more.
Your backpack is full.
You failed to synthesize the item.
(What should I have it do?)
Water the fields
Return it to the First Forest
Take care!
Harvest the crops
See you later!
Ride on its back?
Return it to the hut?
Hmm, what should I do?
Stop it from its task.
You can rest from tomorrow.
(I don't have any huts.
(The hut's full of monsters.
I can't catch any more!)
(I asked this one to do a job.
(This one's working hard.
I came to %b %0.
call %0 now?
Okay, I %2 that name.
more time(s).
for the winter.
already being handled.)
```

Note the printf-style **format placeholders** (`%0`, `%2`, `%b`) embedded in
the text — confirming these are live game strings, and the `%n` digits are
argument indices.

## rfTxt samples (clean, complete)

- `rfTxtCardError.bin`: "The data is corrupted" / "and will be deleted." /
  "Could not access the data." / "Power off and reinsert the DS Card."
- `rfTxtChat.bin`: "Closest friend" / "Connection status of your friend" /
  "Friend Roster" / "This is your Friend Code!"
- `rfTxtStaffRoll.bin`: "Rune Factory" / "- STAFF -" / "- CAST -" /
  "- GAME STAFF -" / "Producer" / "Scenario supervisor"
- `rfTxtSchedule.bin`: "New Year's Day" / "Jean's Birthday" /
  "Melody's Birthday"

## Cross-reference with F3/F4 (arm9/arm7 code strings)

The F3/F4 string exports (`analysis/reports/arm9_strings.txt`,
`arm7_strings.txt`) contain mostly code identifiers/garbage, not display text —
the game's visible text lives in the FS files, not arm9 code. One related
find: arm9 `0x2110950..0x2110992` holds character-mapping tables
(`abcdeFGHIJ` / `fghijKLMNO` / `klmnoPQRST` / `pqrstUVWXY`) — **HYPOTHESIS**
these relate to the name-entry/character palette; not pursued in I4.

## Done-when checklist

- [x] `analysis/reports/text_samples.md` exists.
- [x] >=20 readable decoded lines from a real `txt/` file (26 shown from
      `txt/event.bin`; 5,855 available).
- [x] Encoding identified with evidence: **UTF-8** (1099/1099 rfTxt strings
      valid; multibyte punctuation/palette chars decoded).