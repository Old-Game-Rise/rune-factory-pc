// @category RuneFactory
// @Description Task F4: cross-reference report for ARM7 strings.
//   All 13 strings from analysis/reports/arm7_strings.txt (Task F2) are
//   covered. For each: re-verify bytes at the address (ASCII or UTF16LE
//   encoding), scan all readable memory for 4-byte LE words equal to the
//   string address (literal-pool entries / data-table pointers), report the
//   containing function (if any) + up to 4 preceding instructions per
//   occurrence, and list Ghidra's recorded references.
//   Writes analysis/reports/arm7_string_xrefs.md.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript string_xrefs_arm7.java
// @author rune-factory-pc RE project
// @id string_xrefs_arm7

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;

import java.io.File;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

public class string_xrefs_arm7 extends ghidra.app.script.GhidraScript {

    // All strings from analysis/reports/arm7_strings.txt (Task F2).
    // Entry: {address hex, encoding ("ASCII"/"UTF16LE"), expected text}.
    // Bytes are re-verified against the program before use (rule 2).
    private static final String[][] STRINGS = {
        {"0x238323d", "ASCII", "PE <"},
        {"0x238c748", "ASCII", "UUUU3333"},
        {"0x238cf54", "ASCII", "AVPT"},
        {"0x238d308", "ASCII", "AVPT"},
        {"0x238ffbe", "ASCII", "%+16<AGLQUZ^bfjmpsuxz{}~~"},
        {"0x23900f5", "ASCII", "&3?IT\\dmt{"},
        {"0x2397098", "ASCII", "gfff"},
        {"0x2397a56", "ASCII", "/!80"},
        {"0x23a0057", "ASCII", ":%&@"},
        {"0x23a8998", "ASCII", "2.78.00"},
        {"0x23a83fa", "UTF16LE", "$0H`l"},
        {"0x23a862a", "UTF16LE", " !&),-./034567e"},
        {"0x23a8670", "UTF16LE", "'M]^_`adf"},
    };

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no active project.");
            return;
        }
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm7").getFile("arm7");
        if (df == null) {
            println("ERROR: /arm7/arm7 not found — run import_arm7.java first (Task E2).");
            return;
        }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        Memory memory = program.getMemory();
        Listing listing = program.getListing();

        // Read all readable blocks once into memory for the word scan.
        List<byte[]> blocks = new ArrayList<>();
        List<Long> bases = new ArrayList<>();
        for (MemoryBlock block : memory.getBlocks()) {
            byte[] buf = new byte[(int) block.getSize()];
            try {
                memory.getBytes(block.getStart(), buf);
                blocks.add(buf);
                bases.add(block.getStart().getOffset());
            } catch (Exception e) {
                println("WARN: cannot read block " + block.getName() + ": " + e.getMessage());
            }
        }

        StringBuilder md = new StringBuilder();
        md.append("# ARM7 string cross-references\n\n");
        md.append("Generated 2026-12-22 by `analysis/scripts/string_xrefs_arm7.java`\n");
        md.append("(Task F4). Covers all 13 strings from `analysis/reports/arm7_strings.txt`\n");
        md.append("(Task F2); each string's bytes re-verified against program memory before\n");
        md.append("use. Reference discovery: (a) scan of all 4-byte LE words equal to the\n");
        md.append("string address across all readable memory blocks (literal-pool entries and\n");
        md.append("data-table pointers), (b) Ghidra's recorded references to the address.\n\n");

        int totalOcc = 0;
        for (String[] ks : STRINGS) {
            long addr = Long.parseUnsignedLong(ks[0].substring(2), 16);
            String text = ks[2];
            boolean utf16 = ks[1].equals("UTF16LE");

            // 1. Verify bytes at address (encoding-aware).
            byte[] expect;
            if (utf16) {
                expect = new byte[text.length() * 2];
                for (int i = 0; i < text.length(); i++) {
                    expect[i * 2] = (byte) text.charAt(i);
                    expect[i * 2 + 1] = 0;
                }
            } else {
                expect = text.getBytes("US-ASCII");
            }
            byte[] actual = new byte[expect.length];
            Address a = program.getAddressFactory().getDefaultAddressSpace().getAddress(addr);
            memory.getBytes(a, actual);
            boolean ok = java.util.Arrays.equals(expect, actual);
            md.append("## `").append(ks[0]).append("` (").append(ks[1]).append(") — `")
              .append(esc(text)).append("`\n\n");
            if (!ok) {
                md.append("**ERROR: bytes at address do not match expected text — "
                    + "address wrong, do not trust this section.**\n\n");
                println("ERROR: mismatch at " + ks[0]);
                continue;
            }
            md.append("Bytes verified. ");

            // 2. Word scan for 4-byte LE occurrences of the address value.
            int[] occBytes = new int[] {
                (int) (addr & 0xFF), (int) ((addr >> 8) & 0xFF),
                (int) ((addr >> 16) & 0xFF), (int) ((addr >> 24) & 0xFF)
            };
            List<Long> occs = new ArrayList<>();
            for (int b = 0; b < blocks.size(); b++) {
                byte[] buf = blocks.get(b);
                long base = bases.get(b);
                for (int i = 0; i + 3 < buf.length; i++) {
                    if ((buf[i] & 0xFF) == occBytes[0] && (buf[i + 1] & 0xFF) == occBytes[1] &&
                        (buf[i + 2] & 0xFF) == occBytes[2] && (buf[i + 3] & 0xFF) == occBytes[3]) {
                        occs.add(base + i);
                    }
                }
            }
            totalOcc += occs.size();
            md.append("4-byte LE pointer occurrences: **").append(occs.size()).append("**\n\n");

            // 3. Context for each occurrence.
            for (Long occ : occs) {
                Address oa = program.getAddressFactory().getDefaultAddressSpace()
                    .getAddress(occ);
                Function fn = program.getFunctionManager().getFunctionContaining(oa);
                md.append("- `0x").append(Long.toHexString(occ)).append("`");
                if (fn != null) {
                    md.append(" in `").append(fn.getName()).append("`");
                } else {
                    md.append(" (no function — data region)");
                }
                Instruction ins = listing.getInstructionAt(oa);
                if (ins != null) {
                    md.append("; disasm at occurrence: `").append(ins.toString()).append("`");
                }
                md.append("\n");
                // Up to 4 preceding instructions (likely LDR using this pool slot).
                int found = 0;
                for (long d = 4; d <= 16 && found < 4; d += 4) {
                    Instruction prev = listing.getInstructionAt(
                        program.getAddressFactory().getDefaultAddressSpace()
                            .getAddress(occ - d));
                    if (prev != null) {
                        md.append("  - `0x").append(Long.toHexString(occ - d)).append("` `")
                            .append(prev.toString()).append("`\n");
                        found++;
                    }
                }
            }

            // 4. Ghidra recorded references to the string address.
            List<Reference> refs = new ArrayList<>();
            for (var it = program.getReferenceManager().getReferencesTo(a); it.hasNext(); ) {
                refs.add(it.next());
            }
            md.append("Ghidra references to string address: ").append(refs.size()).append("\n");
            for (Reference r : refs) {
                md.append("- `0x").append(Long.toHexString(r.getFromAddress().getOffset()))
                    .append("` -> `").append(r.getReferenceType()).append("`\n");
            }
            md.append("\n");
        }

        md.append("---\n\nTotal 4-byte pointer occurrences across all strings: ")
          .append(totalOcc).append("\n");

        File out = new File("analysis/reports/arm7_string_xrefs.md");
        out.getParentFile().mkdirs();
        try (PrintWriter w = new PrintWriter(out, "UTF-8")) {
            w.print(md);
        }
        println("Wrote " + out.getPath() + " (" + STRINGS.length + " strings, " +
            totalOcc + " pointer occurrences)");
        program.release(this);
    }

    private static String esc(String s) {
        return s.replace("|", "\\|").replace("`", "'");
    }
}