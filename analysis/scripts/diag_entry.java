// @category RuneFactory
// @Description Diagnostic: what is at ARM9 entry 0x02000800? Bytes, listing
//   state, function membership. Debug helper.
// @author rune-factory-pc RE project
// @id diag_entry

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.listing.Program;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Function;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

public class diag_entry extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        AddressSpace space = program.getAddressFactory().getDefaultAddressSpace();
        Address entry = space.getAddress(0x02000800L);

        MemoryBlock blk = program.getMemory().getBlock(entry);
        println("Block at entry: " + (blk != null ? blk.getName() : "NULL"));

        byte[] buf = new byte[16];
        try {
            program.getMemory().getBytes(entry, buf);
            StringBuilder sb = new StringBuilder();
            for (byte b : buf) sb.append(String.format("%02x ", b));
            println("Bytes at 0x02000800: " + sb);
        } catch (Exception e) {
            println("Bytes read failed: " + e);
        }

        Listing listing = program.getListing();
        Instruction instr = listing.getInstructionAt(entry);
        println("Instruction at entry: " + (instr != null ? instr.toString() : "NULL"));
        Data data = listing.getDataAt(entry);
        println("Data at entry: " + (data != null ? data.toString() : "NULL"));

        Function fn = program.getFunctionManager().getFunctionAt(entry);
        println("Function at entry: " + (fn != null ? fn.getName() : "NULL"));
        Function containing = program.getFunctionManager().getFunctionContaining(entry);
        println("Function containing entry: " +
            (containing != null ? containing.getName() + " @ " + containing.getEntryPoint() : "NULL"));

        program.release(this);
    }
}