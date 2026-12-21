// @category RuneFactory
// @Description Task D4: add ITCM, DTCM and IO memory blocks to the arm9 program
//   in the current project. Addresses are evidence-based (docs/memory_map.md,
//   Task C1/C5; GBATEK dsmemorymaps.md + dsmemorycontrolcacheandtcm.md):
//   - ITCM: 32KB @ 0x00000000, fixed not moveable (GBATEK NDS9 map; notes
//     memory-map-tcm.md). Executable/readable (code TCM). Uninitialized.
//   - DTCM: 16KB @ 0x027e0000 — the game's actual base (VERIFIED in Task C1:
//     startup zeroes it, sets SP inside, IRQ slot at 0x027e3ffc). NOT the
//     GBATEK default 0x027c0000 — the game base is ground truth. Read/write,
//     not executable. Uninitialized.
//   - IO: 0x04000000, ARM9 I/O ports (GBATEK). PU region 0 is 64MB but we use
//     a conservative 4KB (register block size); HYPOTHESIS on exact size —
//     expand later if needed. Read/write/execute, volatile, uninitialized.
//   Blocks that already exist are skipped (idempotent). Overlapping ranges are
//   rejected by Ghidra (MemoryMapDB.checkRange), so sizes/addresses must not
//   intersect existing blocks.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript add_mem_blocks.java
// @author rune-factory-pc RE project
// @id add_mem_blocks

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.lang.Language;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSpace;

public class add_mem_blocks extends ghidra.app.script.GhidraScript {

    private static final long ITCM_BASE = 0x00000000L;
    private static final long ITCM_SIZE = 0x8000L;        // 32KB
    private static final long DTCM_BASE = 0x027e0000L;    // game base (C1 VERIFIED)
    private static final long DTCM_SIZE = 0x4000L;        // 16KB
    private static final long IO_BASE   = 0x04000000L;    // ARM9 I/O ports
    private static final long IO_SIZE   = 0x1000L;        // 4KB (HYPOTHESIS: register block)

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
        int txId = program.startTransaction("add_mem_blocks (Task D4)");
        try {
        Memory mem = program.getMemory();
        AddressSpace space = program.getAddressFactory().getDefaultAddressSpace();

        println("Program: " + df.getPathname() + "  language: " +
            program.getLanguage().getLanguageID());
        println("Existing blocks before D4:");
        for (MemoryBlock b : mem.getBlocks()) {
            println("  " + b.getName() + ": " + b.getStart() + ".." + b.getEnd());
        }

        // ITCM: code TCM, R-X (no write — it is instruction memory).
        addBlock(mem, space, "ITCM", ITCM_BASE, ITCM_SIZE,
            /*read*/ true, /*write*/ false, /*exec*/ true,
            "32KB ITCM @ 0x00000000 (GBATEK: fixed, not moveable)");
        // DTCM: data TCM, RW- (not executable).
        addBlock(mem, space, "DTCM", DTCM_BASE, DTCM_SIZE,
            true, true, false,
            "16KB DTCM @ 0x027e0000 (game base, Task C1 VERIFIED; IRQ slot at +0x3FFC)");
        // IO: register window, RWX, volatile (hardware changes without notice).
        addBlock(mem, space, "IO", IO_BASE, IO_SIZE,
            true, true, true,
            "ARM9 I/O ports @ 0x04000000 (GBATEK; 4KB size HYPOTHESIS)");

        println("Blocks after D4:");
        for (MemoryBlock b : mem.getBlocks()) {
            println("  " + b.getName() + ": " + b.getStart() + ".." + b.getEnd() +
                " R=" + b.isRead() + " W=" + b.isWrite() + " X=" + b.isExecute() +
                " V=" + b.isVolatile() + " init=" + b.isInitialized());
        }
        println("Done. Next: Task D5 (auto-analysis), D6 (function export).");
        } finally {
            program.endTransaction(txId, true);
        }
        // Persist to the project database (endTransaction alone does NOT save).
        program.save("Task D4: added ITCM/DTCM/IO blocks", monitor);
        println("Done. Next: Task D5 (auto-analysis), D6 (function export).");
        program.release(this);
    }

    private void addBlock(Memory mem, AddressSpace space, String name,
            long base, long size, boolean read, boolean write, boolean exec,
            String note) throws Exception {
        if (mem.getBlock(name) != null) {
            println("SKIP: block '" + name + "' already exists (" + note + ")");
            return;
        }
        Address start = space.getAddress(base);
        MemoryBlock blk = mem.createUninitializedBlock(name, start, size, false);
        blk.setRead(read);
        blk.setWrite(write);
        blk.setExecute(exec);
        if ("IO".equals(name)) {
            blk.setVolatile(true);
        }
        // Leave uninitialized: TCM/IO have no file backing; contents are runtime.
        println("CREATED: " + name + " " + start + ".." + blk.getEnd() + " — " + note);
    }
}