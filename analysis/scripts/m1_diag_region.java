// @category RuneFactory
// @Description Task M1: diagnose why 0x02024024/0x02025080 have no function
//   in the fresh analysis. (1) Raw byte dump at both addresses (first 32
//   bytes) — check for valid ARM encodings. (2) List function entries within
//   0x02024000..0x02025200 to see what Ghidra DID create there. (3) Check
//   references TO 0x02024024 and 0x02025080 (are they called?).
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript m1_diag_region.java
// @author rune-factory-pc RE project
// @id m1_diag_region

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressFactory;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;

public class m1_diag_region extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        if (df == null) { println("ERROR: /arm9/arm9 not found"); return; }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        FunctionManager fm = program.getFunctionManager();
        AddressFactory af = program.getAddressFactory();
        Memory mem = program.getMemory();

        long[] addrs = { 0x02024024L, 0x02025080L };
        for (long base : addrs) {
            println("=== Raw bytes @ 0x" + Long.toHexString(base) + " (32 bytes) ===");
            Address a = af.getDefaultAddressSpace().getAddress(base);
            byte[] buf = new byte[32];
            mem.getBytes(a, buf);
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < 32; i += 4) {
                int w = ((buf[i] & 0xff)) | ((buf[i+1] & 0xff) << 8) |
                        ((buf[i+2] & 0xff) << 16) | ((buf[i+3] & 0xff) << 24);
                sb.append(String.format("%08x: %08x  ", base + i, w));
                if ((i & 0xf) == 12) { println("  " + sb); sb.setLength(0); }
            }
            if (sb.length() > 0) println("  " + sb);
        }

        println("\n=== Function entries in 0x02023f00..0x02025300 ===");
        Address lo = af.getDefaultAddressSpace().getAddress(0x02023f00L);
        Address hi = af.getDefaultAddressSpace().getAddress(0x02025300L);
        FunctionIterator fit = fm.getFunctions(true);
        int n = 0;
        while (fit.hasNext()) {
            Function f = fit.next();
            Address e = f.getEntryPoint();
            if (e.compareTo(lo) >= 0 && e.compareTo(hi) <= 0) {
                println(String.format("  %s entry 0x%08x body %s",
                    f.getName(), e.getOffset(), f.getBody()));
                if (++n >= 30) { println("  ... cap"); break; }
            }
        }
        if (n == 0) println("  NO functions in range");

        println("\n=== References to 0x02024024 and 0x02025080 ===");
        for (long t : addrs) {
            Address ta = af.getDefaultAddressSpace().getAddress(t);
            var refs = program.getReferenceManager().getReferencesTo(ta);
            int c = 0;
            for (var ref : refs) {
                if (c++ >= 6) { println("  ... more"); break; }
                Function f = fm.getFunctionContaining(ref.getFromAddress());
                println(String.format("  -> 0x%08x from 0x%08x in %s [%s]",
                    t, ref.getFromAddress().getOffset(),
                    f != null ? f.getName() : "NO FUNC", ref.getReferenceType()));
            }
            if (c == 0) println(String.format("  -> 0x%08x: no references", t));
        }

        program.release(this);
    }
}