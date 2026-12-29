// @category RuneFactory
// @Description Task M1: dump the three functions containing 'af1' displacement
//   instructions (FUN_0204abac, FUN_0207a978, FUN_020aef28) — candidates for
//   the map loader / collision gate. Full pseudocode + BL targets + callers.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_dump3.java
// @author rune-factory-pc RE project
// @id m1_dump3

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

public class m1_dump3 extends ghidra.app.script.GhidraScript {

    private static final String[] NAMES = {
        "FUN_0204abac", "FUN_0207a978", "FUN_020aef28"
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
        Listing listing = program.getListing();
        DecompInterface dec = new DecompInterface();
        dec.openProgram(program);

        for (String name : NAMES) {
            Function f = null;
            var fit = fm.getFunctions(true);
            while (fit.hasNext()) {
                Function cand = fit.next();
                if (cand.getName().equals(name)) { f = cand; break; }
            }
            if (f == null) { println(name + ": NOT FOUND"); continue; }
            println("\n########## " + name + " entry 0x" +
                Long.toHexString(f.getEntryPoint().getOffset()) +
                " body " + f.getBody() + " ##########");

            // 'af1' instructions
            InstructionIterator it = listing.getInstructions(f.getBody(), true);
            while (it.hasNext()) {
                Instruction instr = it.next();
                String text = instr.toString();
                if (text.contains("af1") || text.contains("AF1")) {
                    println("  AF1-REF @ 0x" +
                        Long.toHexString(instr.getAddress().getOffset()) + ": " + text);
                }
            }

            // BL targets
            it = listing.getInstructions(f.getBody(), true);
            while (it.hasNext()) {
                Instruction instr = it.next();
                String mn = instr.getMnemonicString();
                if ("BL".equals(mn) || "BLX".equals(mn)) {
                    println("  BL -> " + instr.getDefaultOperandRepresentation(0) +
                        " @ 0x" + Long.toHexString(instr.getAddress().getOffset()));
                }
            }

            // Callers
            println("  callers:");
            var refs = program.getReferenceManager().getReferencesTo(f.getEntryPoint());
            int c = 0;
            for (var ref : refs) {
                if (c++ >= 8) { println("    ... more"); break; }
                Function caller = fm.getFunctionContaining(ref.getFromAddress());
                println(String.format("    from 0x%08x in %s",
                    ref.getFromAddress().getOffset(),
                    caller != null ? caller.getName() : "NO FUNC"));
            }
            if (c == 0) println("    none");

            // Pseudocode
            DecompileResults res = dec.decompileFunction(f, 180, monitor);
            if (res != null && res.getDecompiledFunction() != null) {
                String[] lines = res.getDecompiledFunction().getC().split("\n");
                println("  pseudocode (" + lines.length + " lines):");
                for (int j = 0; j < Math.min(130, lines.length); j++) {
                    println("  | " + lines[j]);
                }
                if (lines.length > 130) println("  ... truncated");
            } else {
                println("  decompile failed");
            }
        }

        dec.dispose();
        program.release(this);
    }
}