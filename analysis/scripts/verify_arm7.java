// @category RuneFactory
// @Description Verify the arm7 program in the project: language, load address,
//   memory size, block count. Task E2 verification (modeled on verify_import.java,
//   Task D3).
// @author rune-factory-pc RE project
// @id verify_arm7

import ghidra.framework.model.Project;
import ghidra.program.model.lang.Language;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.framework.model.DomainFile;
import ghidra.framework.model.ProjectData;

public class verify_arm7 extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no project.");
            return;
        }
        ProjectData pd = project.getProjectData();
        DomainFile df = pd.getRootFolder().getFolder("arm7").getFile("arm7");
        if (df == null) {
            println("ERROR: /arm7 not found in project.");
            return;
        }
        println("Program path: " + df.getPathname());
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        Language lang = program.getLanguage();
        println("Language: " + lang.getLanguageID());
        println("Compiler spec: " + program.getCompilerSpec().getCompilerSpecID());
        MemoryBlock[] blocks = program.getMemory().getBlocks();
        println("Memory blocks: " + blocks.length);
        for (MemoryBlock b : blocks) {
            println("  Block '" + b.getName() + "': start=" + b.getStart() +
                " end=" + b.getEnd() + " size=0x" + Long.toHexString(b.getSize()) +
                " readable=" + b.isRead() + " writable=" + b.isWrite() +
                " executable=" + b.isExecute());
        }
        println("Total memory size: 0x" + Long.toHexString(program.getMemory().getSize()));
        program.release(this);
        println("Done.");
    }
}