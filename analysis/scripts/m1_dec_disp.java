// @category RuneFactory
// @Description Task M1: find LDR/STR instructions with REGISTER+DISPLACEMENT
//   addressing where the displacement is 0xaf1c (or nearby 0xaf00..0xaf40),
//   by decoding the raw ARM encoding (not instruction text). ARM LDR/STR
//   immediate: cond 010 P U B W L Rn Rt imm12 — displacement = imm12 (U=1) or
//   -imm12 (U=0). Also reports the word at DAT_02083098 region and any
//   function containing displacement hits.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_dec_disp.java
// @author rune-factory-pc RE project
// @id m1_dec_disp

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
import ghidra.program.model.mem.Memory;

public class m1_dec_disp extends ghidra.app.script.GhidraScript {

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
        Memory mem = program.getMemory();

        // Decode every instruction word; find LDR/STR (P=1,U bit) with
        // displacement in 0xaf00..0xaf40.
        println("=== LDR/STR with register+disp in 0xaf00..0xaf40 ===");
        Address start = program.getMemory().getBlocks()[0].getStart();
        Address end = program.getMemory().getBlocks()[0].getEnd();
        java.util.Map<String, java.util.List<String>> byFunc =
            new java.util.LinkedHashMap<>();
        long addr = start.getOffset();
        while (addr <= end.getOffset()) {
            Address a = af.getDefaultAddressSpace().getAddress(addr);
            int w;
            try { w = mem.getInt(a); } catch (Exception e) { addr += 4; continue; }
            // ARM single data transfer: bits 27-26 = 01 (P=1), bit 24+25...
            // Encoding: cond[31:28] 0100 P U B W L Rn[19:16] Rt[15:12] imm12[11:0]
            // LDR: bits 27-26 = 01, bit 20 (L) = 1 for load, bit 24+25 vary.
            // Simpler: bits 27-26 == 0b01 and bits 25-24 != 0b00 (not LDRM-like)...
            // Use: (w >> 26) & 3 == 1  (bits 27-26 = 01) and bit 20 set = LDR.
            int bits2726 = (w >> 26) & 3;
            int L = (w >> 20) & 1;
            int P = (w >> 24) & 1;
            int U = (w >> 23) & 1;
            if (bits2726 == 1 && P == 1 && L == 1) {  // LDR immediate
                int imm = w & 0xfff;
                if (U == 0) imm = -imm;
                if (imm >= 0xaf00 && imm <= 0xaf40) {
                    Instruction instr = listing.getInstructionAt(a);
                    String text = instr != null ? instr.toString() : "?";
                    Function f = fm.getFunctionContaining(a);
                    String key = f != null ? f.getName() + " @ 0x" +
                        Long.toHexString(f.getEntryPoint().getOffset()) :
                        "NOFUNC @ 0x" + Long.toHexString(addr);
                    byFunc.computeIfAbsent(key, k -> new java.util.ArrayList<>())
                        .add(String.format("0x%x: %s  (disp=%d)", addr, text, imm));
                }
            }
            addr += 4;
        }
        println("  functions with hits: " + byFunc.size());
        for (var e : byFunc.entrySet()) {
            println("  " + e.getKey());
            for (String s : e.getValue()) println("      " + s);
        }

        // Also: what data is at 0x02083098 (report's map-context pointer)?
        println("\n=== Words at 0x02083090..0x020830b0 ===");
        for (long d = 0x02083090L; d <= 0x020830b0L; d += 4) {
            Address a = af.getDefaultAddressSpace().getAddress(d);
            int w = mem.getInt(a);
            println(String.format("  0x%08x: 0x%08x", d, w));
        }

        program.release(this);
    }
}