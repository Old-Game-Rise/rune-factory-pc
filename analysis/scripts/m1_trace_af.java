// @category RuneFactory
// @Description Task M1: trace the map-context offsets (+0xaf14/+0xaf1c region)
//   to find the map loader and the collision gate. The scene machine case 2
//   reads *(param_1+0xaf14); the report says the terrain layer pointer is at
//   map+0xaf1c and the map-context pointer at DAT_02083098. Strategy:
//   (1) find all instructions referencing displacement 0xaf14..0xaf30 (LDR/STR
//       with those offsets) and group by function;
//   (2) for each candidate function, print entry + size + the referencing
//       instructions;
//   (3) decompile the top candidates (most refs).
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_trace_af.java
// @author rune-factory-pc RE project
// @id m1_trace_af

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

public class m1_trace_af extends ghidra.app.script.GhidraScript {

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

        // Scan all instructions for LDR/STR with displacement in 0xaf10..0xaf30.
        println("=== Instructions with displacement 0xaf10..0xaf30 ===");
        Address start = program.getMemory().getBlocks()[0].getStart();
        InstructionIterator it = listing.getInstructions(start, true);
        java.util.Map<String, java.util.List<String>> byFunc =
            new java.util.LinkedHashMap<>();
        java.util.Map<String, Function> funcByName = new java.util.HashMap<>();
        int total = 0;
        while (it.hasNext()) {
            Instruction instr = it.next();
            String mn = instr.getMnemonicString();
            if (!mn.startsWith("LDR") && !mn.startsWith("STR")) continue;
            String text = instr.toString();
            // Check for #0xafXX displacement (Ghidra prints e.g. [r3,#0xaf1c])
            boolean hit = false;
            for (int off = 0xaf10; off <= 0xaf30; off += 4) {
                if (text.contains(String.format("#0x%x", off)) ||
                    text.contains(String.format("[#0x%x]", off))) { hit = true; break; }
            }
            if (!hit) continue;
            Address a = instr.getAddress();
            Function f = fm.getFunctionContaining(a);
            String key = f != null ? f.getName() + " @ 0x" +
                Long.toHexString(f.getEntryPoint().getOffset()) :
                "NOFUNC @ 0x" + Long.toHexString(a.getOffset());
            if (f != null) funcByName.putIfAbsent(f.getName(), f);
            byFunc.computeIfAbsent(key, k -> new java.util.ArrayList<>())
                .add(String.format("0x%x: %s", a.getOffset(), text));
            total++;
        }
        println("  total hits: " + total + " in " + byFunc.size() + " functions");
        for (var e : byFunc.entrySet()) {
            println("  " + e.getKey() + " (" + e.getValue().size() + " refs)");
            for (String s : e.getValue()) {
                if (e.getValue().size() <= 6) println("      " + s);
            }
            if (e.getValue().size() > 6) println("      ... (" +
                (e.getValue().size() - 6) + " more)");
        }

        // Decompile functions with >= 3 refs (likely the map loader / gate).
        println("\n=== Pseudocode for functions with >= 3 refs ===");
        DecompInterface dec = new DecompInterface();
        dec.openProgram(program);
        int shown = 0;
        for (var e : byFunc.entrySet()) {
            if (e.getValue().size() < 3 || shown >= 4) continue;
            shown++;
            // Resolve the function from the collected map.
            String fname = e.getKey().split(" @ ")[0];
            Function f = funcByName.get(fname);
            if (f == null) { println("  cannot resolve " + fname); continue; }
            println("\n--- " + fname + " (entry 0x" +
                Long.toHexString(f.getEntryPoint().getOffset()) + ") ---");
            DecompileResults res = dec.decompileFunction(f, 120, monitor);
            if (res != null && res.getDecompiledFunction() != null) {
                String[] lines = res.getDecompiledFunction().getC().split("\n");
                println("  pseudocode (" + lines.length + " lines):");
                for (int j = 0; j < Math.min(100, lines.length); j++) {
                    println("  | " + lines[j]);
                }
                if (lines.length > 100) println("  ... truncated");
            }
        }

        dec.dispose();
        program.release(this);
    }
}