// @category RuneFactory
// @Description N1b: inspect the persistent arm9 program's startup/main-loop
//   region (0x02000800-0x02002000). Reports which functions exist there,
//   finds direct callers of the frame tick FUN_02024824 (0x02024824) and the
//   scene machines, and decompiles the outer main loop + startup chain into
//   analysis/reports/n1_boot_region_decomp.c
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -noanalysis -postScript n1_boot_region.java
// @author rune-factory-pc RE project
// @id n1_boot_region

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.framework.model.DomainFile;
import ghidra.framework.model.DomainFolder;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.program.model.symbol.Reference;
import ghidra.util.task.TaskMonitor;

import java.io.FileWriter;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

public class n1_boot_region extends ghidra.app.script.GhidraScript {

    private static final long REGION_START = 0x02000800L;
    private static final long REGION_END   = 0x02002000L; // exclusive
    private static final long FRAME_TICK   = 0x02024824L;
    private static final long SCENE_SM     = 0x02024024L;
    private static final long BOOT_INTRO   = 0x020E8488L;
    private static final String OUT_PATH   = "analysis/reports/n1_boot_region_decomp.c";

    @Override
    public void run() throws Exception {
        // Open the persistent arm9 program.
        DomainFolder folder = getState().getProject().getProjectData()
                                         .getFolder("arm9");
        DomainFile df = null;
        for (DomainFile f : folder.getFiles()) {
            if (f.getName().startsWith("arm9")) { df = f; break; }
        }
        if (df == null) { println("ERROR: no arm9 program file in folder 'arm9'"); return; }
        Program program = (Program) df.getDomainObject(this, true, false, monitor);
        println("Opened: " + program.getName());

        Address start = program.getAddressFactory().getDefaultAddressSpace()
                               .getAddress(REGION_START);
        Address end   = program.getAddressFactory().getDefaultAddressSpace()
                               .getAddress(REGION_END);
        Listing listing = program.getListing();

        // 1. What functions already exist in the region?
        StringBuilder sb = new StringBuilder();
        sb.append("// N1b boot-region inventory: functions with entry in [0x").append(Long.toHexString(REGION_START));
        sb.append(", 0x").append(Long.toHexString(REGION_END)).append(")\n");
        List<Function> regionFuncs = new ArrayList<Function>();
        for (Function f : program.getFunctionManager().getFunctions(true)) {
            Address e = f.getEntryPoint();
            if (e.getOffset() >= REGION_START && e.getOffset() < REGION_END) {
                regionFuncs.add(f);
                sb.append("FUNC ").append(e).append("  ").append(f.getName())
                  .append("  body=").append(f.getBody().getNumAddresses()).append(" bytes\n");
            }
        }
        println(sb.toString());

        // 2. If the region is empty, disassemble it and seed functions at BL targets.
        if (regionFuncs.isEmpty()) {
            println("Region has no functions; disassembling [start,end) and seeding.");
            DisassembleCommand dc = new DisassembleCommand(start, new AddressSet(start, end), true);
            dc.applyTo(program);
            // Seed functions at every branch target inside the region that is
            // not already inside a function.
            int seeded = 0;
            for (Instruction ins = listing.getInstructionAt(start);
                 ins != null && ins.getAddress().getOffset() < REGION_END;
                 ins = listing.getInstructionAfter(ins.getAddress())) {
                String mn = ins.getMnemonicString();
                if (mn.equals("BL") || mn.equals("B") || mn.equals("BX")) {
                    Object[] ops = ins.getOpObjects(0);
                    if (ops.length > 0 && ops[0] instanceof Address) {
                        Address t = (Address) ops[0];
                        if (t.getOffset() >= REGION_START && t.getOffset() < REGION_END
                            && program.getFunctionManager().getFunctionContaining(t) == null) {
                            CreateFunctionCmd cfc = new CreateFunctionCmd(t);
                            cfc.applyTo(program);
                            seeded++;
                        }
                    }
                }
            }
            println("Seeded " + seeded + " functions.");
            for (Function f : program.getFunctionManager().getFunctions(true)) {
                Address e = f.getEntryPoint();
                if (e.getOffset() >= REGION_START && e.getOffset() < REGION_END) {
                    sb.append("FUNC ").append(e).append("  ").append(f.getName())
                      .append("  body=").append(f.getBody().getNumAddresses()).append(" bytes\n");
                }
            }
            println(sb.toString());
        }

        // 3. Direct callers of frame tick / scene machines (any address).
        sb.append("\n// Direct callers (BL references) of key functions:\n");
        long[] keys = { FRAME_TICK, SCENE_SM, BOOT_INTRO };
        List<Address> loopCandidates = new ArrayList<Address>();
        for (long k : keys) {
            Address ka = program.getAddressFactory().getDefaultAddressSpace().getAddress(k);
            for (Reference r : program.getReferenceManager().getReferencesTo(ka)) {
                Instruction from = listing.getInstructionAt(r.getFromAddress());
                if (from != null && from.getMnemonicString().startsWith("BL")) {
                    sb.append("CALLER of 0x").append(Long.toHexString(k)).append(": ")
                      .append(from.getAddress()).append(" in ")
                      .append(descFunc(program, from.getAddress())).append("\n");
                    if (k == FRAME_TICK) loopCandidates.add(from.getAddress());
                }
            }
        }
        println(sb.toString());

        // 4. Decompile: startup chain + outer loop candidates.
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(program);
        PrintWriter w = new PrintWriter(new FileWriter(OUT_PATH));
        w.println("// N1b decompiled boot/main-loop region (auto-generated)");
        w.println("// Program: " + program.getName());
        List<Function> targets = new ArrayList<Function>();
        // functions in region
        for (Function f : program.getFunctionManager().getFunctions(true)) {
            Address e = f.getEntryPoint();
            if (e.getOffset() >= REGION_START && e.getOffset() < REGION_END) targets.add(f);
        }
        // containing functions of BL callers of the frame tick
        for (Address a : loopCandidates) {
            Function f = program.getFunctionManager().getFunctionContaining(a);
            if (f != null && !targets.contains(f)) targets.add(f);
        }
        // the startup entry stubs
        for (long a : new long[] { 0x02000800L, 0x02000C3CL }) {
            Address aa = program.getAddressFactory().getDefaultAddressSpace().getAddress(a);
            Function f = program.getFunctionManager().getFunctionContaining(aa);
            if (f != null && !targets.contains(f)) targets.add(f);
        }
        w.println("// targets: " + targets.size());
        for (Function f : targets) {
            w.println("\n// ===== " + f.getEntryPoint() + " " + f.getName() + " =====");
            DecompileResults res = decomp.decompileFunction(f, 180, monitor);
            if (res.getDecompiledFunction() == null) {
                w.println("// DECOMPILE FAILED: " + res.getErrorMessage());
            } else {
                w.println(res.getDecompiledFunction().getC());
            }
        }
        w.close();
        decomp.dispose();
        println("Wrote " + targets.size() + " decompilations to " + OUT_PATH);
    }

    private static String descFunc(Program p, Address a) {
        Function f = p.getFunctionManager().getFunctionContaining(a);
        return f == null ? "<no function>" : (f.getEntryPoint() + " " + f.getName());
    }
}
