// @category RuneFactory
// @Description Task F3: cross-reference report for key ARM9 strings.
//   For each key string (selected from analysis/reports/arm9_strings.txt,
//   addresses verified against program bytes at runtime):
//     1. re-verify the string bytes at its address,
//     2. scan the whole program memory for 4-byte LE words equal to the
//        string address (literal-pool entries / data-table pointers),
//     3. for each occurrence report the containing function (if any), the
//        instruction at the occurrence (if disassembled), and up to 4
//        preceding instructions (the likely LDR that loads the pool slot),
//     4. list Ghidra's recorded references to the string address.
//   Writes analysis/reports/arm9_string_xrefs.md.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript string_xrefs_arm9.java
// @author rune-factory-pc RE project
// @id string_xrefs_arm9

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

public class string_xrefs_arm9 extends ghidra.app.script.GhidraScript {

    // Key strings selected from analysis/reports/arm9_strings.txt (Task F1).
    // Each entry: {address hex string, expected text}. Bytes are re-verified
    // against the program before use (rule 2: never guess).
    private static final String[][] KEY_STRINGS = {
        {"0x2000b87", "![SDK+NINTENDO:BACKUP]"},
        {"0x2000ba0", "[SDK+Actimagine:VX]"},
        {"0x2000bb4", "[SDK+NINTENDO:DWC1.2.30000.060622.1851_DWC_1_2]"},
        {"0x2000be4", "[SDK+UBIQUITOUS:CPS]"},
        {"0x2000bfc", "[SDK+NINTENDO:WiFi1.0.30000.0603161109]"},
        {"0x2000c24", "[SDK+UBIQUITOUS:SSL]"},
        {"0x20fea08", "INFINITY"},
        {"0x20ffc68", "/res/sound_data.sdat"},
        {"0x2107ee4", "Assertion (%s) failed in \"%s\", function \"%s\", line %d"},
        {"0x2107f44", "%m/%d/%y"},
        {"0x2107f5c", "%I:%M:%S %p"},
        {"0x2107f68", "%a %b %e %T %Y"},
        {"0x21082c8", "St9exception"},
        {"0x21083c0", "exception"},
        {"0x2108430", "vector length error"},
        {"0x210eefc", "vector.h"},
        {"0x210ef34", "vector.h"},
        {"0x210ef6c", "vector.h"},
        {"0x210fd58", "Jul 10 2007"},
        {"0x210fd64", "15:29:24"},
        {"0x210fd94", "- SOUND TEST -"},
    };

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no active project.");
            return;
        }
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        if (df == null) {
            println("ERROR: /arm9/arm9 not found — run import_arm9.java first (Task D3).");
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
        md.append("# ARM9 key string cross-references\n\n");
        md.append("Generated 2026-12-22 by `analysis/scripts/string_xrefs_arm9.java`\n");
        md.append("(Task F3). Key strings selected from `analysis/reports/arm9_strings.txt`\n");
        md.append("(Task F1); each string's bytes re-verified against program memory before\n");
        md.append("use. Reference discovery: (a) scan of all 4-byte LE words equal to the\n");
        md.append("string address across all readable memory blocks (literal-pool entries and\n");
        md.append("data-table pointers), (b) Ghidra's recorded references to the address.\n\n");

        int totalOcc = 0;
        for (String[] ks : KEY_STRINGS) {
            long addr = Long.parseUnsignedLong(ks[0].substring(2), 16);
            String text = ks[1];

            // 1. Verify bytes at address.
            byte[] expect = text.getBytes("US-ASCII");
            byte[] actual = new byte[expect.length];
            Address a = program.getAddressFactory().getDefaultAddressSpace().getAddress(addr);
            memory.getBytes(a, actual);
            boolean ok = java.util.Arrays.equals(expect, actual);
            md.append("## `").append(ks[0]).append("` — `").append(esc(text)).append("`\n\n");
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

        md.append("---\n\nTotal 4-byte pointer occurrences across all key strings: ")
          .append(totalOcc).append("\n");

        File out = new File("analysis/reports/arm9_string_xrefs.md");
        out.getParentFile().mkdirs();
        try (PrintWriter w = new PrintWriter(out, "UTF-8")) {
            w.print(md);
        }
        println("Wrote " + out.getPath() + " (" + KEY_STRINGS.length + " key strings, " +
            totalOcc + " pointer occurrences)");
        program.release(this);
    }

    private static String esc(String s) {
        return s.replace("|", "\\|").replace("`", "'");
    }
}