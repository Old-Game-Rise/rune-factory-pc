// @category RuneFactory
// @Description Task M1 probe: verify the collision-chain addresses from
//   map_collision_re.md §13 against the freshly re-imported arm9 program.
//   Checks: (1) what functions exist at the Ghidra addresses cited in the
//   report (FUN_02082eb4 gate, FUN_020830b0 resolver, FUN_02082d84 dispatcher,
//   FUN_0203aed8 bitmap probe, FUN_02043524 record probe); (2) dumps the gate
//   function's BL call targets; (3) dumps the gate function's pseudocode.
//   Ghidra 12.2 API: Function.getEntryPoint()/getBody() (AddressSetView),
//   DecompInterface.openProgram/decompileFunction, Instruction
//   .getDefaultOperandRepresentation(int).
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_probe_gate.java
// @author rune-factory-pc RE project
// @id m1_probe_gate

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressFactory;
import ghidra.program.model.address.AddressRange;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;

public class m1_probe_gate extends ghidra.app.script.GhidraScript {

    // Addresses cited in map_collision_re.md §13.3/§13.4 (Ghidra addresses).
    private static final long[] REPORT_ADDR = {
        0x02082d84L,  // dispatcher
        0x020830b0L,  // wall-slide resolver
        0x02082eb4L,  // walkability gate
        0x0203aed8L,  // terrain bitmap probe (report: Ghidra 0x0203aed8)
        0x02043524L,  // record-table solid probe
        0x0203be78L,  // 3D-object matcher
        0x02041f9cL,  // world->tile projection
    };

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        if (df == null) { println("ERROR: /arm9/arm9 not found"); return; }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        FunctionManager fm = program.getFunctionManager();
        AddressFactory af = program.getAddressFactory();

        println("=== 1. Functions at report-cited addresses ===");
        for (long a : REPORT_ADDR) {
            Address addr = af.getDefaultAddressSpace().getAddress(a);
            Function f = fm.getFunctionContaining(addr);
            if (f != null) {
                println(String.format("  0x%08x -> %s (entry 0x%08x, body %s)",
                    a, f.getName(), f.getEntryPoint().getOffset(), f.getBody()));
            } else {
                println(String.format("  0x%08x -> NO FUNCTION (data or unanalyzed)", a));
            }
        }

        println("=== 2. Gate BL call targets ===");
        Address gateAddr = af.getDefaultAddressSpace().getAddress(0x02082eb4L);
        Function gate = fm.getFunctionContaining(gateAddr);
        if (gate != null) {
            println("  gate: " + gate.getName() + " @ 0x" +
                Long.toHexString(gate.getEntryPoint().getOffset()) +
                " body " + gate.getBody());
            Listing listing = program.getListing();
            InstructionIterator it = listing.getInstructions(gate.getBody(), true);
            int blCount = 0;
            while (it.hasNext() && blCount < 40) {
                Instruction instr = it.next();
                String mn = instr.getMnemonicString();
                if ("BL".equals(mn) || "BLX".equals(mn)) {
                    String target = instr.getDefaultOperandRepresentation(0);
                    println("    BL @ 0x" +
                        Long.toHexString(instr.getAddress().getOffset()) +
                        " -> " + target);
                    blCount++;
                }
            }
        } else {
            println("  gate address has no function — address mapping differs!");
        }

        println("=== 3. Gate pseudocode ===");
        if (gate != null) {
            DecompInterface dec = new DecompInterface();
            try {
                if (dec.openProgram(program)) {
                    DecompileResults res = dec.decompileFunction(gate, 60, monitor);
                    if (res != null && res.getDecompiledFunction() != null) {
                        String code = res.getDecompiledFunction().getC();
                        String[] lines = code.split("\n");
                        for (int i = 0; i < Math.min(80, lines.length); i++) {
                            println("  | " + lines[i]);
                        }
                        println("  ... (" + lines.length + " lines total)");
                    } else {
                        println("  decompile failed: " +
                            (res != null ? res.getErrorMessage() : "null result"));
                    }
                } else {
                    println("  openProgram failed");
                }
            } finally {
                dec.dispose();
            }
        }
        program.release(this);
    }
}