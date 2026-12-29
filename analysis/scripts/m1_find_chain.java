// @category RuneFactory
// @Description Task M1: locate the true collision-chain functions by semantic
//   signatures, not by the report's (misaligned) addresses. Searches:
//   1. Immediate 0x5000 (20480, the wall-slide velocity) in ARM instructions
//      — MOVs/ADDS/SUBS/CMPS with that operand.
//   2. References to offset 0xaf1c (map+0xaf1c, the terrain-layer pointer)
//      — LDR [rN, #0xaf1c] etc.
//   3. The walkability bit-extract pattern from FUN_0203ae04's report
//      description: (z>>2)*width + (x>>2) indexing with 2-bpp bit extraction
//      ((3-(x&3))*2).
//   Prints candidate functions containing each hit with entry + size.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_find_chain.java
// @author rune-factory-pc RE project
// @id m1_find_chain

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

public class m1_find_chain extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        if (df == null) { println("ERROR: /arm9/arm9 not found"); return; }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        FunctionManager fm = program.getFunctionManager();
        Listing listing = program.getListing();

        println("=== Scan 1: immediate 0x5000 (slide velocity 20480) ===");
        scanImmediate(program, listing, fm, 0x5000);

        println("\n=== Scan 2: LDR with offset 0xaf1c (map+0xaf1c) ===");
        // LDR Rt, [Rn, #imm] — imm encoded as u12; Ghidra shows the computed
        // offset. We scan all LDR instructions and check operand text.
        scanLdrOffset(program, listing, fm, 0xaf1c);

        println("\n=== Scan 3: functions referencing DAT_02083098 (map ctx) ===");
        // The report says *DAT_02083098 = current map-context pointer, read
        // 8x inside the gate. Find xrefs to that data address.
        Address ctx = program.getAddressFactory().getDefaultAddressSpace()
            .getAddress(0x02083098L);
        var xrefs = program.getReferenceManager().getReferencesTo(ctx);
        int n = 0;
        for (var ref : xrefs) {
            if (n++ >= 12) { println("  ... more"); break; }
            Address from = ref.getFromAddress();
            Function f = fm.getFunctionContaining(from);
            println("  ref @ 0x" + Long.toHexString(from.getOffset()) +
                " in " + (f != null ? f.getName() + " (entry 0x" +
                Long.toHexString(f.getEntryPoint().getOffset()) + ")" : "NO FUNC") +
                "  [" + ref.getReferenceType() + "]");
        }
        if (n == 0) println("  no references found to 0x02083098");

        program.release(this);
    }

    private void scanImmediate(Program program, Listing listing,
            FunctionManager fm, int value) throws Exception {
        Address start = program.getMemory().getBlocks()[0].getStart();
        Address end = program.getMemory().getBlocks()[0].getEnd();
        InstructionIterator it = listing.getInstructions(start, true);
        int count = 0;
        java.util.Set<String> seen = new java.util.HashSet<>();
        while (it.hasNext()) {
            Instruction instr = it.next();
            if (instr.getAddress().compareTo(end) > 0) break;
            String text = instr.toString();
            // Match the literal value in any operand representation.
            if (text.contains(String.format("0x%x", value)) ||
                text.contains(String.valueOf(value))) {
                Address a = instr.getAddress();
                Function f = fm.getFunctionContaining(a);
                String key = f != null ? f.getName() : ("@" + a);
                if (seen.add(key)) {
                    println("  " + (f != null
                        ? f.getName() + " (entry 0x" +
                          Long.toHexString(f.getEntryPoint().getOffset()) +
                          ", body " + f.getBody() + ")"
                        : "NO FUNC @ 0x" + Long.toHexString(a.getOffset())));
                    println("      " + text);
                    count++;
                    if (count >= 15) { println("  ... cap reached"); break; }
                }
            }
        }
        if (count == 0) println("  no hits");
    }

    private void scanLdrOffset(Program program, Listing listing,
            FunctionManager fm, int offset) throws Exception {
        Address start = program.getMemory().getBlocks()[0].getStart();
        Address end = program.getMemory().getBlocks()[0].getEnd();
        InstructionIterator it = listing.getInstructions(start, true);
        int count = 0;
        java.util.Set<String> seen = new java.util.HashSet<>();
        while (it.hasNext()) {
            Instruction instr = it.next();
            if (instr.getAddress().compareTo(end) > 0) break;
            if (!"LDR".equals(instr.getMnemonicString()) &&
                !"LDRB".equals(instr.getMnemonicString()) &&
                !"LDRH".equals(instr.getMnemonicString())) continue;
            String text = instr.toString();
            if (text.contains(String.format("0x%x", offset)) ||
                text.contains("[#" + offset + "]") ||
                text.contains(", #" + offset)) {
                Address a = instr.getAddress();
                Function f = fm.getFunctionContaining(a);
                String key = f != null ? f.getName() : ("@" + a);
                if (seen.add(key)) {
                    println("  " + (f != null
                        ? f.getName() + " (entry 0x" +
                          Long.toHexString(f.getEntryPoint().getOffset()) + ")"
                        : "NO FUNC @ 0x" + Long.toHexString(a.getOffset())));
                    println("      " + text);
                    count++;
                    if (count >= 15) { println("  ... cap reached"); break; }
                }
            }
        }
        if (count == 0) println("  no hits");
    }
}