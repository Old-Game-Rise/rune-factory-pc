// Task L4 Phase 2h: locate the writer of the player entity world position.
//
// Two tiers:
//   T1 (strong): a register is loaded from [reg, #0x28] (the entity pointer
//     from ctx+0x28, per Phase 2e/2f) AND that same register later stores to
//     +0x00/+0x08 (world x/z) and loads from +0x10 (direction).
//   T2 (weak):  shape only (store +0/+8, load +0x10) on any register.
//
// Headless addr = runtime - 0x02000000; report/MCP addr = runtime + 0x800.
// Run:
//   analyzeHeadless <proj> L4_writer -process arm9.bin -noanalysis -readOnly \
//     -scriptPath tools -postScript EntWriter.java
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import java.util.*;
import java.util.regex.*;

public class EntWriter extends GhidraScript {
    static final int CI = Pattern.CASE_INSENSITIVE;
    static final Pattern STORE = Pattern.compile(
        "\\bstr(b?|h?)\\s+r\\d+,\\s*\\[(r\\d+)(?:,\\s*#(0x[0-9a-fA-F]+|\\d+))?\\]", CI);
    static final Pattern LOAD = Pattern.compile(
        "\\bldr(b?|sh?|sb?)\\s+r\\d+,\\s*\\[(r\\d+)(?:,\\s*#(0x[0-9a-fA-F]+|\\d+))?\\]", CI);
    // ldr rDEST, [rBASE, #off]  -- capture dest reg + offset
    static final Pattern LOADEX = Pattern.compile(
        "\\bldr(b?|sh?|sb?)\\s+(r\\d+),\\s*\\[(r\\d+)(?:,\\s*#(0x[0-9a-fA-F]+|\\d+))?\\]", CI);

    static int off(String g) {
        return g == null ? 0 : Integer.decode(g);
    }

    @Override
    public void run() throws Exception {
        int t1 = 0, t2 = 0;
        FunctionIterator fi = currentProgram.getFunctionManager().getFunctions(true);
        while (fi.hasNext()) {
            Function f = fi.next();
            Map<String, Set<Integer>> stores = new HashMap<>();
            Map<String, Set<Integer>> loads = new HashMap<>();
            Set<String> entregs = new HashSet<>();
            Iterator<Instruction> it = currentProgram.getListing()
                    .getInstructions(f.getBody(), true);
            while (it.hasNext()) {
                String s = it.next().toString();
                Matcher m = STORE.matcher(s);
                if (m.find()) {
                    stores.computeIfAbsent(m.group(2), k -> new HashSet<>())
                          .add(off(m.group(3)));
                }
                Matcher l = LOAD.matcher(s);
                if (l.find()) {
                    loads.computeIfAbsent(l.group(2), k -> new HashSet<>())
                         .add(off(l.group(3)));
                }
                Matcher le = LOADEX.matcher(s);
                if (le.find() && off(le.group(4)) == 0x28) {
                    entregs.add(le.group(2));
                }
            }
            boolean strong = false, weak = false;
            String sb = null, detail = "";
            for (String b : stores.keySet()) {
                Set<Integer> st = stores.get(b);
                Set<Integer> ld = loads.get(b);
                if (st.contains(0) && st.contains(8) && ld != null && ld.contains(0x10)) {
                    weak = true;
                    if (entregs.contains(b)) {
                        strong = true;
                        sb = b;
                        detail = " store=" + st + " load=" + ld;
                        break;
                    }
                }
            }
            if (strong) {
                println("T1 FUNC " + f.getEntryPoint() + " " + f.getName()
                        + " base=" + sb + detail);
                t1++;
            } else if (weak) {
                println("T2 FUNC " + f.getEntryPoint() + " " + f.getName());
                t2++;
            }
        }
        println("T1_COUNT=" + t1 + " T2_COUNT=" + t2);
    }
}