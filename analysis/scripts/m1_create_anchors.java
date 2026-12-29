// @category RuneFactory
// @Description Task M1: create functions at known-good code anchors that the
//   fresh auto-analysis missed (0x02024024 scene machine, 0x02025080 frame
//   tick — both verified valid ARM prologues in m1_diag_region). Then:
//   (1) decompile both, (2) list their BL targets, (3) find callers of the
//   scene machine (who dispatches into it). This re-anchors the H2/H4/J1
//   findings in the current project so the collision chain can be traced
//   from the frame tick downward.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_create_anchors.java
// @author rune-factory-pc RE project
// @id m1_create_anchors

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
import ghidra.program.model.symbol.SourceType;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;

public class m1_create_anchors extends ghidra.app.script.GhidraScript {

    private static final long[] ANCHORS = { 0x02024024L, 0x02025080L };
    private static final String[] NAMES = { "maybe_scene_machine", "maybe_frame_tick" };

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

        int tx = program.startTransaction("m1 create anchor functions");
        Function[] funcs = new Function[ANCHORS.length];
        try {
            for (int i = 0; i < ANCHORS.length; i++) {
                Address a = af.getDefaultAddressSpace().getAddress(ANCHORS[i]);
                Function existing = fm.getFunctionContaining(a);
                if (existing != null) {
                    println("already a function: 0x" + Long.toHexString(ANCHORS[i]) +
                        " -> " + existing.getName());
                    funcs[i] = existing;
                    continue;
                }
                // Explicit body range: entry .. entry+0x400 (both anchors are
                // mid-size functions; Ghidra's auto-detect failed here).
                ghidra.program.model.address.AddressSet body =
                    new ghidra.program.model.address.AddressSet(
                        a, af.getDefaultAddressSpace().getAddress(ANCHORS[i] + 0x400));
                Function f = fm.createFunction(NAMES[i], a, body, SourceType.ANALYSIS);
                println("created " + NAMES[i] + " @ 0x" +
                    Long.toHexString(ANCHORS[i]) + " body " + f.getBody());
                funcs[i] = f;
            }
        } finally {
            program.endTransaction(tx, true);
        }
        program.save("m1: anchor functions", monitor);

        DecompInterface dec = new DecompInterface();
        dec.openProgram(program);

        for (int i = 0; i < funcs.length; i++) {
            Function f = funcs[i];
            if (f == null) continue;
            println("\n=== " + f.getName() + " @ 0x" +
                Long.toHexString(f.getEntryPoint().getOffset()) + " ===");

            // BL targets
            InstructionIterator it = listing.getInstructions(f.getBody(), true);
            while (it.hasNext()) {
                Instruction instr = it.next();
                String mn = instr.getMnemonicString();
                if ("BL".equals(mn) || "BLX".equals(mn)) {
                    println("  BL -> " + instr.getDefaultOperandRepresentation(0) +
                        " @ 0x" + Long.toHexString(instr.getAddress().getOffset()));
                }
            }

            // Pseudocode (cap 70 lines)
            DecompileResults res = dec.decompileFunction(f, 120, monitor);
            if (res != null && res.getDecompiledFunction() != null) {
                String[] lines = res.getDecompiledFunction().getC().split("\n");
                println("  pseudocode (" + lines.length + " lines):");
                for (int j = 0; j < Math.min(70, lines.length); j++) {
                    println("  | " + lines[j]);
                }
                if (lines.length > 70) println("  ... truncated");
            }
        }

        // Callers of the scene machine (indirect dispatch expected — J1 noted
        // the frame tick calls it via jump table / function pointer).
        println("\n=== References to 0x02024024 (scene machine) ===");
        Address sm = af.getDefaultAddressSpace().getAddress(0x02024024L);
        var refs = program.getReferenceManager().getReferencesTo(sm);
        int c = 0;
        for (var ref : refs) {
            if (c++ >= 8) { println("  ... more"); break; }
            Function f = fm.getFunctionContaining(ref.getFromAddress());
            println(String.format("  from 0x%08x in %s [%s]",
                ref.getFromAddress().getOffset(),
                f != null ? f.getName() : "NO FUNC", ref.getReferenceType()));
        }
        if (c == 0) println("  no references");

        dec.dispose();
        program.release(this);
    }
}