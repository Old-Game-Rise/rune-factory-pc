// Task L4 Phase 2h: locate the writer of the player entity world position.
// Scan every function for a base register used BOTH as:
//   - store base at offset 0x00 and 0x08 (world x / z)
//   - load  base at offset 0x10        (direction/facing)
// Uses regex on disassembly text (robust to operand-API differences).
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import java.util.*;
import java.util.regex.*;

public class find_ent_writer extends GhidraScript {
    static final Pattern STORE = Pattern.compile(
        "\\bstr(b?|h?)\\s+r\\d+,\\s*\\[(r\\d+)(?:,\\s*#(0x[0-9a-fA-F]+|\\d+))?\\]");
    static final Pattern LOAD = Pattern.compile(
        "\\bldr(b?|sh?|sb?)\\s+r\\d+,\\s*\\[(r\\d+)(?:,\\s*#(0x[0-9a-fA-F]+|\\d+))?\\]");

    @Override
    public void run() throws Exception {
        int reported = 0;
        FunctionIterator fi = currentProgram.getFunctionManager().getFunctions(true);
        while (fi.hasNext() && reported < 60) {
            Function f = fi.next();
            Map<String, Set<Integer>> stores = new HashMap<>();
            Map<String, Set<Integer>> loads = new HashMap<>();
            Iterator<Instruction> it = currentProgram.getListing()
                    .getInstructions(f.getFunctionStart(), true);
            while (it.hasNext()) {
                String s = it.next().toString();
                Matcher m = STORE.matcher(s);
                if (m.find()) {
                    int off = m.group(3) == null ? 0 : Integer.decode(m.group(3));
                    stores.computeIfAbsent(m.group(2), k -> new HashSet<>()).add(off);
                }
                Matcher l = LOAD.matcher(s);
                if (l.find()) {
                    int off = l.group(3) == null ? 0 : Integer.decode(l.group(3));
                    loads.computeIfAbsent(l.group(2), k -> new HashSet<>()).add(off);
                }
            }
            for (String b : stores.keySet()) {
                Set<Integer> st = stores.get(b);
                Set<Integer> ld = loads.get(b);
                if (st.contains(0) && st.contains(8) && ld != null && ld.contains(0x10)) {
                    println("FUNC " + f.getEntryPoint() + " " + f.getName()
                            + "  base=" + b + " store=" + st + " load=" + ld);
                    reported++;
                    break;
                }
            }
        }
        println("CANDIDATES=" + reported);
    }
}