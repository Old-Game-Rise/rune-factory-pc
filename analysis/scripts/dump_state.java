// @category RuneFactory
// @Description Dump current state of /arm9/arm9: blocks, instruction count,
//   function count, entry instruction. Debug helper for Task D validation.
// @author rune-factory-pc RE project
// @id dump_state

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.address.AddressSpace;

public class dump_state extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        AddressSpace space = program.getAddressFactory().getDefaultAddressSpace();

        println("Program: " + df.getPathname());
        println("Language: " + program.getLanguage().getLanguageID());
        println("Blocks:");
        for (MemoryBlock b : program.getMemory().getBlocks()) {
            println("  " + b.getName() + ": " + b.getStart() + ".." + b.getEnd() +
                " size=0x" + Long.toHexString(b.getSize()) +
                " R=" + b.isRead() + " W=" + b.isWrite() + " X=" + b.isExecute() +
                " V=" + b.isVolatile() + " init=" + b.isInitialized());
        }
        println("Instructions: " + program.getListing().getNumInstructions());
        long numFunc = 0;
        for (var it = program.getFunctionManager().getFunctions(true); it.hasNext(); ) {
            it.next();
            numFunc++;
        }
        println("Functions: " + numFunc);
        Instruction entry =
            program.getListing().getInstructionAt(space.getAddress(0x02000800L));
        println("Entry 0x02000800: " + (entry != null ? entry.getMnemonicString() : "NULL"));
        program.release(this);
    }
}