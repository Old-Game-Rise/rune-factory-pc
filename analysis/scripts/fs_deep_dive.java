// @category RuneFactory
// @Description Task I6a (cont): deep-dive FUN_0202fb34 (references
//   /res/sound_data.sdat via pointer table at 0x202fc60). Dumps:
//     1. Full decompile-independent disassembly of FUN_0202fb34.
//     2. All direct callers (BL/BX to the entry).
//     3. The pointer table at 0x202fc60: dump 16 u32 words, resolve each
//        to a string if it points into readable memory.
//     4. Callees of FUN_0202fb34 (BL targets within the function body).
//   Appends to analysis/reports/fs_open_candidates.md.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript fs_deep_dive.java
// @author rune-factory-pc RE project
// @id fs_deep_dive

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceManager;

import java.io.File;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

public class fs_deep_dive extends ghidra.app.script.GhidraScript {

    private static final long FUNC = 0x0202fb34L;
    private static final long TABLE = 0x0202fc60L;

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) { println("ERROR: no active project."); return; }
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        Memory memory = program.getMemory();
        ghidra.program.model.address.AddressSpace space =
            program.getAddressFactory().getDefaultAddressSpace();

        StringBuilder md = new StringBuilder();
        md.append("\n---\n\n# Deep dive: FUN_0202fb34 (Task I6a cont)\n\n");

        // 1. Full disassembly
        md.append("## Full disassembly of `0x0202fb34`\n\n```\n");
        Function fn = program.getFunctionManager().getFunctionAt(space.getAddress(FUNC));
        Address a = space.getAddress(FUNC);
        long end = fn != null ? fn.getBody().getMaxAddress().getOffset() : FUNC + 0x200;
        while (a.getOffset() <= end) {
            Instruction ins = program.getListing().getInstructionAt(a);
            if (ins == null) break;
            md.append(String.format("  %08x:  %s%n",
                ins.getAddress().getOffset(), ins.toString().replace("|", "\\|")));
            a = space.getAddress(a.getOffset() + ins.getLength());
        }
        md.append("```\n\n");

        // 2. Callers
        md.append("## Direct callers of `0x0202fb34`\n\n");
        Address fa = space.getAddress(FUNC);
        int ncall = 0;
        for (Reference r : program.getReferenceManager().getReferencesTo(fa)) {
            ncall++;
            Address from = r.getFromAddress();
            Function cf = program.getFunctionManager().getFunctionContaining(from);
            Instruction ins = program.getListing().getInstructionAt(from);
            md.append("- `0x").append(Long.toHexString(from.getOffset())).append("` (")
              .append(r.getReferenceType()).append(")");
            if (cf != null) md.append(" in `").append(cf.getName()).append("`");
            if (ins != null) md.append(": `").append(ins.toString().replace("|", "\\|")).append("`");
            md.append("\n");
        }
        md.append("Total: ").append(ncall).append("\n\n");

        // 3. Pointer table at 0x202fc60
        md.append("## Pointer table at `0x202fc60` (16 words)\n\n");
        byte[] buf = new byte[64];
        memory.getBytes(space.getAddress(TABLE), buf);
        for (int i = 0; i < 16; i++) {
            long word = (buf[i * 4] & 0xFF) | ((buf[i * 4 + 1] & 0xFF) << 8) |
                ((buf[i * 4 + 2] & 0xFF) << 16) | ((long) (buf[i * 4 + 3] & 0xFF) << 24);
            md.append("- [").append(i).append("] `0x").append(Long.toHexString(TABLE + i * 4))
              .append("` = `0x").append(Long.toHexString(word)).append("`");
            // try to resolve as string
            if (word > 0x02000000L && word < 0x02200000L) {
                try {
                    byte[] sb = new byte[32];
                    memory.getBytes(space.getAddress(word), sb);
                    StringBuilder s = new StringBuilder();
                    for (byte b : sb) {
                        if (b == 0) break;
                        s.append((b >= 0x20 && b < 0x7F) ? (char) b : '.');
                    }
                    if (s.length() > 0) md.append(" -> \"").append(s).append("\"");
                } catch (Exception e) { /* unreadable */ }
            }
            md.append("\n");
        }
        md.append("\n");

        // 4. Callees (BL targets from within the function)
        md.append("## Callees (BL/BX targets inside `0x0202fb34`)\n\n");
        if (fn != null) {
            a = space.getAddress(FUNC);
            while (a.getOffset() <= end) {
                Instruction ins = program.getListing().getInstructionAt(a);
                if (ins == null) break;
                String t = ins.toString();
                if (t.startsWith("bl ") || t.startsWith("blx ") || t.contains("bl\t")) {
                    md.append("- `0x").append(Long.toHexString(a.getOffset())).append("` `")
                      .append(t.replace("|", "\\|")).append("`\n");
                }
                a = space.getAddress(a.getOffset() + ins.getLength());
            }
        }

        File out = new File("analysis/reports/fs_open_candidates.md");
        try (PrintWriter w = new PrintWriter(new java.io.FileOutputStream(out, true))) {
            w.print(md);
        }
        println("Appended deep dive to " + out.getPath());
        program.release(this);
    }
}