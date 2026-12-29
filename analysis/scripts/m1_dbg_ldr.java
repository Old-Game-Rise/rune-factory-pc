// @category RuneFactory
// @Description Task M1 debug: print sample LDR/STR instruction text from the
//   frame tick + scene machine regions to learn Ghidra 12.2's operand format,
//   then count instructions whose text contains "af1" (hex displacement
//   fragment) across the whole binary.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_dbg_ldr.java
// @author rune-factory-pc RE project
// @id m1_dbg_ldr

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;

public class m1_dbg_ldr extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        if (df == null) { println("ERROR: /arm9/arm9 not found"); return; }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        FunctionManager fm = program.getFunctionManager();
        Listing listing = program.getListing();

        println("=== Sample LDR/STR text in maybe_frame_tick ===");
        Address a = program.getAddressFactory().getDefaultAddressSpace()
            .getAddress(0x02025080L);
        Function f = fm.getFunctionContaining(a);
        if (f != null) {
            InstructionIterator it = listing.getInstructions(f.getBody(), true);
            int n = 0;
            while (it.hasNext() && n < 25) {
                Instruction instr = it.next();
                String mn = instr.getMnemonicString();
                if (mn.startsWith("LDR") || mn.startsWith("STR")) {
                    println("  " + instr.toString());
                    n++;
                }
            }
        }

        println("\n=== Count instructions containing 'af1' (hex frag) ===");
        Address start = program.getMemory().getBlocks()[0].getStart();
        InstructionIterator it2 = listing.getInstructions(start, true);
        int hits = 0;
        java.util.Set<String> funcs = new java.util.LinkedHashSet<>();
        while (it2.hasNext()) {
            Instruction instr = it2.next();
            String text = instr.toString();
            if (text.contains("af1") || text.contains("AF1")) {
                hits++;
                Function ff = fm.getFunctionContaining(instr.getAddress());
                if (ff != null && funcs.size() < 20) funcs.add(ff.getName());
            }
        }
        println("  hits: " + hits);
        println("  functions: " + funcs);

        program.release(this);
    }
}