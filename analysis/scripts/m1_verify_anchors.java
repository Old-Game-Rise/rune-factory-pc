// @category RuneFactory
// @Description Task M1 sanity check: verify the re-imported arm9 analysis
//   against KNOWN-GOOD anchors from confirmed findings (H2/H4/J1):
//   - frame tick 0x02025080 (calls keypad scanner 0x02013e90 per L5)
//   - scene machine 0x02024024 (jump table 0x0202406c per J1)
//   - keypad scanner 0x02013e90 (L5: KEY_INPUT 0x04000130 read)
//   Also dumps raw words at 0x0202406c (jump table) and checks whether the
//   region around 0x02013e00..0x02014140 (L5 reported Ghidra misalignment)
//   disassembles as valid ARM. Prints function entries near each anchor.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_verify_anchors.java
// @author rune-factory-pc RE project
// @id m1_verify_anchors

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressFactory;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;

public class m1_verify_anchors extends ghidra.app.script.GhidraScript {

    private static final long[] ANCHORS = {
        0x02025080L,  // frame tick (H2)
        0x02024024L,  // scene machine (H4)
        0x02013e90L,  // keypad scanner (L5)
        0x02013fb8L,  // edge detect (L5)
        0x02013f30L,  // auto-repeat (L5)
    };

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        if (df == null) { println("ERROR: /arm9/arm9 not found"); return; }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        FunctionManager fm = program.getFunctionManager();
        Listing listing = program.getListing();
        AddressFactory af = program.getAddressFactory();
        Memory mem = program.getMemory();

        println("=== Functions at known-good anchors ===");
        for (long a : ANCHORS) {
            Address addr = af.getDefaultAddressSpace().getAddress(a);
            Function f = fm.getFunctionContaining(addr);
            if (f != null) {
                println(String.format("  0x%08x -> %s (entry 0x%08x, body %s)",
                    a, f.getName(), f.getEntryPoint().getOffset(), f.getBody()));
            } else {
                println(String.format("  0x%08x -> NO FUNCTION", a));
            }
        }

        println("\n=== Raw disasm at frame tick 0x02025080 (12 instrs) ===");
        dumpDisasm(program, listing, 0x02025080L, 12);

        println("\n=== Raw disasm at scene machine 0x02024024 (12 instrs) ===");
        dumpDisasm(program, listing, 0x02024024L, 12);

        println("\n=== Jump table words at 0x0202406c (8 words) ===");
        for (int i = 0; i < 8; i++) {
            Address a = af.getDefaultAddressSpace().getAddress(0x0202406cL + i * 4);
            int w = mem.getInt(a);
            println(String.format("  0x%08x: 0x%08x", 0x0202406cL + i * 4, w));
        }

        println("\n=== Keypad region 0x02013e90 disasm (16 instrs) ===");
        dumpDisasm(program, listing, 0x02013e90L, 16);

        program.release(this);
    }

    private void dumpDisasm(Program program, Listing listing, long addr, int n) {
        Address a = program.getAddressFactory().getDefaultAddressSpace()
            .getAddress(addr);
        var it = listing.getInstructions(a, true);
        int i = 0;
        while (it.hasNext() && i < n) {
            Instruction instr = it.next();
            println(String.format("  0x%08x: %-8s %s",
                instr.getAddress().getOffset(), instr.getMnemonicString(),
                instr.getDefaultOperandRepresentationList(0)));
            i++;
        }
    }
}