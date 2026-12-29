// @category RuneFactory
// @Description Task M1: locate the true collision chain around the report's
//   0x02082xxx region. The report's addresses are misaligned vs the fresh
//   analysis. Strategy: (1) list ALL function entries in 0x02082c00..0x02083200
//   with sizes; (2) find callers of the bitmap probe region (report says the
//   gate calls FUN_0203aed8-style probes; in this binary the candidate is
//   FUN_0203ae04 or a neighbor) — list xrefs to every function in
//   0x0203ad00..0x0203b000; (3) decompile any function in 0x02082c00..0x02083200
//   that calls into the 0x0203axxx region (the gate->probe pattern).
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_region_scan.java
// @author rune-factory-pc RE project
// @id m1_region_scan

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressFactory;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;

public class m1_region_scan extends ghidra.app.script.GhidraScript {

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

        // (1) Functions in the report's dispatcher/resolver/gate region.
        println("=== Functions in 0x02082c00..0x02083200 ===");
        Address lo = af.getDefaultAddressSpace().getAddress(0x02082c00L);
        Address hi = af.getDefaultAddressSpace().getAddress(0x02083200L);
        FunctionIterator fit = fm.getFunctions(true);
        java.util.List<Function> region = new java.util.ArrayList<>();
        while (fit.hasNext()) {
            Function f = fit.next();
            Address e = f.getEntryPoint();
            if (e.compareTo(lo) >= 0 && e.compareTo(hi) <= 0) {
                println(String.format("  %s entry 0x%08x body %s",
                    f.getName(), e.getOffset(), f.getBody()));
                region.add(f);
            }
        }

        // (2) Xrefs to functions in the bitmap-probe region 0x0203ad00..0x0203b000.
        println("\n=== Xrefs to functions in 0x0203ad00..0x0203b000 ===");
        Address plo = af.getDefaultAddressSpace().getAddress(0x0203ad00L);
        Address phi = af.getDefaultAddressSpace().getAddress(0x0203b000L);
        FunctionIterator fit2 = fm.getFunctions(true);
        java.util.List<Function> probes = new java.util.ArrayList<>();
        while (fit2.hasNext()) {
            Function f = fit2.next();
            Address e = f.getEntryPoint();
            if (e.compareTo(plo) >= 0 && e.compareTo(phi) <= 0) {
                probes.add(f);
            }
        }
        for (Function p : probes) {
            println("  probe candidate: " + p.getName() + " entry 0x" +
                Long.toHexString(p.getEntryPoint().getOffset()));
            var refs = program.getReferenceManager().getReferencesTo(p.getEntryPoint());
            int c = 0;
            for (var ref : refs) {
                if (c++ >= 10) { println("    ... more"); break; }
                Function caller = fm.getFunctionContaining(ref.getFromAddress());
                println(String.format("    called from 0x%08x in %s",
                    ref.getFromAddress().getOffset(),
                    caller != null ? caller.getName() + " (0x" +
                    Long.toHexString(caller.getEntryPoint().getOffset()) + ")" : "NO FUNC"));
            }
            if (c == 0) println("    no callers");
        }

        // (3) Decompile region functions that call into 0x0203a000..0x0203c000.
        println("\n=== Region functions calling into 0x0203a000..0x0203c000 ===");
        Address clo = af.getDefaultAddressSpace().getAddress(0x0203a000L);
        Address chi = af.getDefaultAddressSpace().getAddress(0x0203c000L);
        DecompInterface dec = new DecompInterface();
        dec.openProgram(program);
        for (Function f : region) {
            boolean callsProbe = false;
            InstructionIterator it = listing.getInstructions(f.getBody(), true);
            while (it.hasNext()) {
                Instruction instr = it.next();
                String mn = instr.getMnemonicString();
                if ("BL".equals(mn) || "BLX".equals(mn)) {
                    String t = instr.getDefaultOperandRepresentation(0);
                    // t looks like 0203ae04 or [0203ae04]
                    String hex = t.replaceAll("[^0-9a-fA-F]", "");
                    if (hex.length() >= 6) {
                        long tv;
                        try { tv = Long.parseLong(hex.substring(hex.length() - 8), 16); }
                        catch (NumberFormatException e) { continue; }
                        if (tv >= 0x0203a000L && tv < 0x0203c000L) {
                            callsProbe = true;
                            println("  " + f.getName() + " (0x" +
                                Long.toHexString(f.getEntryPoint().getOffset()) +
                                ") calls 0x" + Long.toHexString(tv));
                        }
                    }
                }
            }
            if (callsProbe) {
                DecompileResults res = dec.decompileFunction(f, 120, monitor);
                if (res != null && res.getDecompiledFunction() != null) {
                    String[] lines = res.getDecompiledFunction().getC().split("\n");
                    println("  pseudocode (" + lines.length + " lines):");
                    for (int j = 0; j < Math.min(90, lines.length); j++) {
                        println("  | " + lines[j]);
                    }
                    if (lines.length > 90) println("  ... truncated");
                }
            }
        }

        dec.dispose();
        program.release(this);
    }
}