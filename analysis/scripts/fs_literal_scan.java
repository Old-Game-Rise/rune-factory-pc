// @category RuneFactory
// @Description Task I6a (cont 4): corrected cart-reference search.
//   Previous scans looked at instruction TEXT for "080000" — wrong, because
//   ARM `ldr rX,[pc,#imm]` loads the address from a literal pool (data word),
//   so the address never appears in the instruction text.
//   This script:
//     1. Scans all readable blocks for 4-byte LE words in cart space
//        (0x08000000..0x08FFFFFF), 4-byte aligned, and reports each with its
//        containing function (if any) — these are literal-pool cart refs.
//     2. Dumps full disassembly of the FS-candidate functions:
//        FUN_02063108, FUN_020b94e8, FUN_020b9714, FUN_02064530, FUN_02063648.
//     3. Searches all instructions for "lsl #3" (file_id*8 = FAT entry stride)
//        and "lsl #2", reporting containing function + context.
//   Writes analysis/reports/fs_literal_scan.md.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript fs_literal_scan.java
// @author rune-factory-pc RE project
// @id fs_literal_scan

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

import java.io.File;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

public class fs_literal_scan extends ghidra.app.script.GhidraScript {

    private static final long[] FS_FUNCS = {
        0x02063108L, 0x020b94e8L, 0x020b9714L, 0x02064530L, 0x02063648L,
    };

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) { println("ERROR: no active project."); return; }
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        Memory memory = program.getMemory();
        AddressSpace space = program.getAddressFactory().getDefaultAddressSpace();

        StringBuilder md = new StringBuilder();
        md.append("# Cart-space literal scan + FS function disasm (Task I6a cont 4)\n\n");

        // --- 1. Scan for cart-space words (literal pools) ---
        md.append("## 1. 4-byte LE words in cart space (0x08000000..0x08FFFFFF)\n\n");
        int cartHits = 0;
        for (MemoryBlock block : memory.getBlocks()) {
            if (!block.isRead()) continue;
            byte[] buf;
            try {
                buf = new byte[(int) block.getSize()];
                memory.getBytes(block.getStart(), buf);
            } catch (Exception e) { continue; }
            long base = block.getStart().getOffset();
            for (int i = 0; i + 4 <= buf.length; i += 4) { // 4-byte aligned
                long word = (buf[i] & 0xFFL) | ((buf[i + 1] & 0xFFL) << 8) |
                    ((buf[i + 2] & 0xFFL) << 16) | ((buf[i + 3] & 0xFFL) << 24);
                if (word >= 0x08000000L && word <= 0x08FFFFFFL) {
                    cartHits++;
                    if (cartHits <= 60) {
                        Address wa = space.getAddress(base + i);
                        Function fn = program.getFunctionManager().getFunctionContaining(wa);
                        md.append("- `0x").append(Long.toHexString(base + i)).append("` = `0x")
                          .append(Long.toHexString(word)).append("`");
                        if (fn != null) md.append(" in `").append(fn.getName()).append("`");
                        else md.append(" (data region)");
                        md.append("\n");
                    }
                }
            }
        }
        md.append("\nTotal cart-space word hits: ").append(cartHits).append("\n\n");

        // --- 2. Full disasm of FS-candidate functions ---
        md.append("## 2. FS-candidate function disassembly\n\n");
        for (long f : FS_FUNCS) {
            Function fn = program.getFunctionManager().getFunctionAt(space.getAddress(f));
            md.append("### `0x").append(Long.toHexString(f)).append("`");
            if (fn != null) md.append(" = `").append(fn.getName()).append("` (size ")
              .append(fn.getBody().getNumAddresses()).append(")");
            else md.append(" (no function)");
            md.append("\n\n```\n");
            if (fn != null) {
                Address a = fn.getEntryPoint();
                long end = fn.getBody().getMaxAddress().getOffset();
                int n = 0;
                while (a.getOffset() <= end && n < 80) {
                    Instruction ins = program.getListing().getInstructionAt(a);
                    if (ins == null) break;
                    md.append(String.format("  %08x:  %s%n",
                        ins.getAddress().getOffset(),
                        ins.toString().replace("|", "\\|")));
                    a = space.getAddress(a.getOffset() + ins.getLength());
                    n++;
                }
            }
            md.append("```\n\n");
        }

        // --- 3. lsl #3 / lsl #2 search (FAT stride / pointer stride) ---
        md.append("## 3. Instructions with 'lsl #3' or 'lsl #2' (index scaling)\n\n");
        int lsl3 = 0, lsl2 = 0;
        List<String> lsl3funcs = new ArrayList<>();
        for (var it = program.getListing().getInstructions(true); it.hasNext(); ) {
            Instruction ins = it.next();
            String t = ins.toString();
            if (t.contains("lsl #3")) {
                lsl3++;
                Function fn = program.getFunctionManager().getFunctionContaining(ins.getAddress());
                if (fn != null && !lsl3funcs.contains(fn.getName()) && lsl3funcs.size() < 40) {
                    lsl3funcs.add(fn.getName() + " @ 0x" +
                        Long.toHexString(fn.getEntryPoint().getOffset()));
                }
            } else if (t.contains("lsl #2")) {
                lsl2++;
            }
        }
        md.append("Count 'lsl #3': ").append(lsl3).append("; 'lsl #2': ").append(lsl2).append("\n\n");
        md.append("Functions containing 'lsl #3' (first 40): ").append(lsl3funcs.size()).append("\n");
        for (String s : lsl3funcs) md.append("- ").append(s).append("\n");

        File out = new File("analysis/reports/fs_literal_scan.md");
        out.getParentFile().mkdirs();
        try (PrintWriter w = new PrintWriter(out, "UTF-8")) { w.print(md); }
        println("Wrote " + out.getPath() + " (cart hits: " + cartHits + ")");
        program.release(this);
    }
}