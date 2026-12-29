// @category RuneFactory
// @Description Task M1: dump the collision-chain functions identified by
//   address-shift correction. map_collision_re.md §13 addresses are RUNTIME
//   addresses; Ghidra entry = runtime - 0x400 (verified: report dispatcher
//   0x02082d84 -> FUN_02082d4c contains it; report resolver 0x020830b0 =
//   FUN_02082ed4's body end; report bitmap probe 0x0203aed8 -> FUN_0203ae04).
//   Dumps (runtime addr -> Ghidra entry):
//     dispatcher 0x02082d84 -> FUN_02082d4c
//     resolver   0x020830b0 -> FUN_02083080? (probe FUN_02083080 too)
//     gate       0x02082eb4 -> FUN_02082e80? (probe FUN_02082e80 too)
//     bitmap     0x0203aed8 -> FUN_0203ae04 (report's "Ghidra" label was wrong)
//     record     0x02043524 -> FUN_02043518
//   For each: pseudocode + BL targets. Also checks what function contains
//   0x020425f8 (map registry per J3) and dumps FUN_02041cb8's tail (the
//   0xa40-byte function ending exactly there).
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_dump_chain.java
// @author rune-factory-pc RE project
// @id m1_dump_chain

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressFactory;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;

public class m1_dump_chain extends ghidra.app.script.GhidraScript {

    // {label, runtime address, expected Ghidra entry (may be null to probe)}
    private static final Object[][] TARGETS = {
        {"dispatcher", 0x02082d84L, 0x02082d4cL},
        {"resolver",   0x020830b0L, 0x02083080L},
        {"gate",       0x02082eb4L, 0x02082e80L},
        {"bitmap",     0x0203aed8L, 0x0203ae04L},
        {"record",     0x02043524L, 0x02043518L},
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
        DecompInterface dec = new DecompInterface();
        dec.openProgram(program);

        for (Object[] t : TARGETS) {
            String label = (String) t[0];
            long runtime = (Long) t[1];
            long expected = (Long) t[2];
            println("\n########## " + label + " (runtime 0x" +
                Long.toHexString(runtime) + ", expected entry 0x" +
                Long.toHexString(expected) + ") ##########");

            // Resolve: function containing expected entry, else containing runtime-0x400.
            Address expAddr = af.getDefaultAddressSpace().getAddress(expected);
            Function f = fm.getFunctionContaining(expAddr);
            if (f == null) {
                Address rtAddr = af.getDefaultAddressSpace().getAddress(runtime - 0x400);
                f = fm.getFunctionContaining(rtAddr);
            }
            if (f == null) { println("  NO FUNCTION at expected entry"); continue; }
            println("  resolved: " + f.getName() + " entry 0x" +
                Long.toHexString(f.getEntryPoint().getOffset()) +
                " body " + f.getBody());

            // BL targets
            Listing listing = program.getListing();
            InstructionIterator it = listing.getInstructions(f.getBody(), true);
            StringBuilder bls = new StringBuilder();
            while (it.hasNext()) {
                Instruction instr = it.next();
                String mn = instr.getMnemonicString();
                if ("BL".equals(mn) || "BLX".equals(mn)) {
                    bls.append("      BL 0x").append(instr.getDefaultOperandRepresentation(0))
                       .append(" @ 0x").append(Long.toHexString(instr.getAddress().getOffset()))
                       .append("\n");
                }
            }
            if (bls.length() > 0) println("  BL targets:\n" + bls);

            // Pseudocode (cap 120 lines)
            DecompileResults res = dec.decompileFunction(f, 120, monitor);
            if (res != null && res.getDecompiledFunction() != null) {
                String[] lines = res.getDecompiledFunction().getC().split("\n");
                println("  pseudocode (" + lines.length + " lines):");
                for (int i = 0; i < Math.min(120, lines.length); i++) {
                    println("  | " + lines[i]);
                }
                if (lines.length > 120) println("  ... truncated");
            } else {
                println("  decompile failed: " +
                    (res != null ? res.getErrorMessage() : "null"));
            }
        }

        // Map registry check: what function contains 0x020425f8?
        println("\n########## map registry 0x020425f8 ##########");
        Address reg = af.getDefaultAddressSpace().getAddress(0x020425f8L);
        Function rf = fm.getFunctionContaining(reg);
        println("  contains: " + (rf != null ? rf.getName() + " entry 0x" +
            Long.toHexString(rf.getEntryPoint().getOffset()) + " body " + rf.getBody()
            : "NO FUNCTION (likely data)"));

        dec.dispose();
        program.release(this);
    }
}