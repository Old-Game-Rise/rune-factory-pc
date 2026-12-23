// @category RuneFactory
// @Description Task I6a (cont 2): identify the FS-layer callees of
//   FUN_0202fb34 (sound loader). For each BL target, dump: name, size,
//   first 16 instructions, and whether it references the cart header
//   region or FNT/FAT. Also scan the whole program for the string
//   "sound_data" to find other path-consumers.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript fs_callees.java
// @author rune-factory-pc RE project
// @id fs_callees

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;

import java.io.File;
import java.io.PrintWriter;

public class fs_callees extends ghidra.app.script.GhidraScript {

    private static final long[] CALLEES = {
        0x02061de4L, 0x020638c4L, 0x02063108L, 0x02064530L,
        0x02063b10L, 0x020648c4L, 0x02064bb8L, 0x02062178L,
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
        md.append("\n---\n\n# FS-layer callees of FUN_0202fb34 (Task I6a cont 2)\n\n");

        for (long target : CALLEES) {
            Address ta = space.getAddress(target);
            Function fn = program.getFunctionManager().getFunctionAt(ta);
            md.append("## `0x").append(Long.toHexString(target)).append("`");
            if (fn != null) {
                md.append(" = `").append(fn.getName()).append("` (size ")
                  .append(fn.getBody().getNumAddresses()).append(")");
            } else {
                md.append(" (no function at entry — data or thunk)");
            }
            md.append("\n\n```\n");
            Address a = ta;
            int count = 0;
            while (count < 16) {
                Instruction ins = program.getListing().getInstructionAt(a);
                if (ins == null) break;
                md.append(String.format("  %08x:  %s%n",
                    ins.getAddress().getOffset(),
                    ins.toString().replace("|", "\\|")));
                a = space.getAddress(a.getOffset() + ins.getLength());
                count++;
            }
            md.append("```\n\n");
        }

        // Scan for "sound_data" / ".sdat" strings in all readable blocks
        md.append("## Strings containing 'sound_data' or '.sdat'\n\n");
        byte[] pat1 = "sound_data".getBytes("US-ASCII");
        byte[] pat2 = ".sdat".getBytes("US-ASCII");
        for (var block : program.getMemory().getBlocks()) {
            if (!block.isInitialized() && !block.isRead()) continue;
            try {
                byte[] buf = new byte[(int) block.getSize()];
                memory.getBytes(block.getStart(), buf);
                for (int i = 0; i + 10 < buf.length; i++) {
                    boolean m1 = true, m2 = true;
                    for (int j = 0; j < pat1.length; j++)
                        if (buf[i + j] != pat1[j]) { m1 = false; break; }
                    for (int j = 0; j < pat2.length; j++)
                        if (buf[i + j] != pat2[j]) { m2 = false; break; }
                    if (m1 || m2) {
                        // print surrounding string
                        int start = i;
                        while (start > 0 && buf[start - 1] >= 0x20 && buf[start - 1] < 0x7F) start--;
                        int end = i;
                        while (end < buf.length && buf[end] >= 0x20 && buf[end] < 0x7F) end++;
                        String s = new String(buf, start, end - start, "US-ASCII");
                        md.append("- `0x").append(Long.toHexString(block.getStart().getOffset() + i))
                          .append("` in block `").append(block.getName()).append("`\": \"")
                          .append(s).append("\"\n");
                    }
                }
            } catch (Exception e) { /* skip unreadable */ }
        }

        File out = new File("analysis/reports/fs_open_candidates.md");
        try (PrintWriter w = new PrintWriter(new java.io.FileOutputStream(out, true))) {
            w.print(md);
        }
        println("Appended callees to " + out.getPath());
        program.release(this);
    }
}