// @category RuneFactory
// @Description Diagnostic: what is disassembled at the start of the ram block
//   and around the entry? Samples listing state at several addresses.
// @author rune-factory-pc RE project
// @id diag_start

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.listing.Program;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Function;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSpace;

public class diag_start extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        AddressSpace space = program.getAddressFactory().getDefaultAddressSpace();
        Listing listing = program.getListing();

        long[] addrs = {0x02000000L, 0x02000100L, 0x020007fcL, 0x02000800L,
                        0x02000804L, 0x02000900L, 0x02001000L, 0x0211ae80L};
        for (long a : addrs) {
            Address addr = space.getAddress(a);
            Instruction i = listing.getInstructionAt(addr);
            Data d = listing.getDataAt(addr);
            Function f = program.getFunctionManager().getFunctionContaining(addr);
            println(String.format("0x%08x: instr=%s data=%s func=%s", a,
                i != null ? i.getMnemonicString() : "null",
                d != null ? d.getDataType().getName() : "null",
                f != null ? f.getName() : "null"));
        }
        program.release(this);
    }
}