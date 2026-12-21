// @category RuneFactory
// @Description Verify the overlay_0 and overlay_1 programs in the project:
//   language, load address, memory size, block count, and (overlay_0) the
//   first word being a valid ARM instruction. Task E5 verification, modeled
//   on verify_arm7.java. Run with:
//     /home/gigabyte/Applications/ghidra_12.2_PUBLIC/support/analyzeHeadless \
//       build rf -scriptPath analysis/scripts -postScript verify_overlays.java
// @author rune-factory-pc RE project
// @id verify_overlays

import ghidra.framework.model.DomainFile;
import ghidra.framework.model.Project;
import ghidra.framework.model.ProjectData;
import ghidra.program.model.lang.Language;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

public class verify_overlays extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no project.");
            return;
        }
        ProjectData pd = project.getProjectData();

        verifyOne(pd, "overlay_0", 0x022d0000L, 0x8bce0L, true);
        verifyOne(pd, "overlay_1", 0x02400000L, 0x20L, false);
        println("Done.");
    }

    private void verifyOne(ProjectData pd, String name, long expectAddr,
            long expectSize, boolean checkFirstWord) throws Exception {
        DomainFile df = pd.getRootFolder().getFolder(name).getFile(name);
        if (df == null) {
            println("ERROR: /" + name + " not found in project.");
            return;
        }
        println("== " + df.getPathname() + " ==");
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        Language lang = program.getLanguage();
        println("  Language: " + lang.getLanguageID());
        MemoryBlock[] blocks = program.getMemory().getBlocks();
        println("  Memory blocks: " + blocks.length);
        for (MemoryBlock b : blocks) {
            println("    '" + b.getName() + "': start=" + b.getStart() +
                " end=" + b.getEnd() + " size=0x" + Long.toHexString(b.getSize()));
        }
        Memory mem = program.getMemory();
        if (mem.getSize() != expectSize) {
            println("  FAIL: memory size 0x" + Long.toHexString(mem.getSize()) +
                " != expected 0x" + Long.toHexString(expectSize));
        } else {
            println("  OK: size == 0x" + Long.toHexString(expectSize));
        }
        if (!blocks[0].getStart().equals(program.getAddressFactory()
                .getDefaultAddressSpace().getAddress(expectAddr))) {
            println("  FAIL: block does not start at 0x" +
                Long.toHexString(expectAddr));
        } else {
            println("  OK: block starts at 0x" + Long.toHexString(expectAddr));
        }
        if (checkFirstWord) {
            // overlay_0 must begin with valid ARM code (Task C3: 0xe59f0008).
            byte[] buf = new byte[4];
            mem.getBlock(blocks[0].getName()).getBytes(
                blocks[0].getStart(), buf, 0, 4);
            long w = ((buf[0] & 0xffL)) | ((buf[1] & 0xffL) << 8) |
                ((buf[2] & 0xffL) << 16) | ((buf[3] & 0xffL) << 24);
            println("  First word: 0x" + Long.toHexString(w));
            if (w == 0xe59f0008L) {
                println("  OK: first word matches Task C3 expected 0xe59f0008");
            } else {
                println("  WARN: first word differs from 0xe59f0008 — investigate");
            }
        }
        program.release(this);
    }
}