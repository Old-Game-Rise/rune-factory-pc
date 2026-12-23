// @category RuneFactory
// @Description Task I6a (cont 3): find the real FS layer by scanning for
//   code that reads the cart header (0x08000000..0x080000FF), which holds
//   the FNT/FAT offsets. Also trace callees-of-callees from the sound
//   loader chain (FUN_02063108 -> 0x020b94e8, 0x020b9714; FUN_02064530 ->
//   0x02063444, 0x02063648, 0x02062004, 0x02062024).
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript fs_find_layer.java
// @author rune-factory-pc RE project
// @id fs_find_layer

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.symbol.Reference;

import java.io.File;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

public class fs_find_layer extends ghidra.app.script.GhidraScript {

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
        md.append("\n---\n\n# Finding the real FS layer (Task I6a cont 3)\n\n");

        // 1. All instructions referencing cart header region 0x08000000..0x080000FF
        //    Scan raw bytes for LDR literals / MOVW that could load from there.
        //    Simpler: scan all disassembled instructions for '0800' addresses.
        md.append("## 1. Instructions referencing cart header region (0x080000xx)\n\n");
        int hits = 0;
        Set<Long> funcs = new LinkedHashSet<>();
        for (var it = program.getListing().getInstructions(true); it.hasNext(); ) {
            Instruction ins = it.next();
            String t = ins.toString();
            // Ghidra prints addresses like 0x08000040 or 08000040
            if (t.matches(".*0x?080000[0-9a-fA-F]{2}.*") || t.matches(".*\\b0800 00[0-9a-fA-F]{2}.*")) {
                hits++;
                Function fn = program.getFunctionManager().getFunctionContaining(ins.getAddress());
                String fnName = fn != null ? fn.getName() : "?";
                if (hits <= 50) {
                    md.append("- `0x").append(Long.toHexString(ins.getAddress().getOffset()))
                      .append("` `").append(t.replace("|", "\\|")).append("` in `")
                      .append(fnName).append("`\n");
                }
                if (fn != null) funcs.add(fn.getEntryPoint().getOffset());
            }
        }
        md.append("\nTotal hits: ").append(hits).append("; functions: ").append(funcs.size()).append("\n\n");

        // 2. Trace callees of the sound-loader chain, 2 levels deep
        md.append("## 2. Callee trace from sound-loader chain\n\n");
        long[] seeds = { 0x02063108L, 0x02064530L, 0x020b94e8L, 0x020b9714L,
                         0x02063444L, 0x02063648L, 0x02062004L, 0x02062024L };
        Set<Long> visited = new LinkedHashSet<>();
        List<Long> queue = new ArrayList<>();
        for (long s : seeds) queue.add(s);
        int depth = 0;
        while (!queue.isEmpty() && depth < 2) {
            List<Long> next = new ArrayList<>();
            for (long addr : queue) {
                if (visited.contains(addr)) continue;
                visited.add(addr);
                Function fn = program.getFunctionManager().getFunctionAt(space.getAddress(addr));
                if (fn == null) {
                    md.append("- `0x").append(Long.toHexString(addr)).append("`: no function\n");
                    continue;
                }
                md.append("- `0x").append(Long.toHexString(addr)).append("` = `")
                  .append(fn.getName()).append("` (size ").append(fn.getBody().getNumAddresses())
                  .append(")\n");
                // find BL targets
                Address a = fn.getEntryPoint();
                long end = fn.getBody().getMaxAddress().getOffset();
                while (a.getOffset() <= end) {
                    Instruction ins = program.getListing().getInstructionAt(a);
                    if (ins == null) break;
                    String t = ins.toString();
                    if (t.startsWith("bl ")) {
                        try {
                            String[] parts = t.split("\\s+");
                            long target = Long.parseUnsignedLong(parts[1], 16);
                            if (!visited.contains(target)) next.add(target);
                        } catch (Exception e) { /* not a plain bl */ }
                    }
                    a = space.getAddress(a.getOffset() + ins.getLength());
                }
            }
            queue = next;
            depth++;
        }

        File out = new File("analysis/reports/fs_open_candidates.md");
        try (PrintWriter w = new PrintWriter(new java.io.FileOutputStream(out, true))) {
            w.print(md);
        }
        println("Appended FS-layer search to " + out.getPath());
        program.release(this);
    }
}