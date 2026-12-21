// @category RuneFactory
// @Description Task E4: export all functions of /arm7/arm7 to
//   analysis/reports/arm7_functions.csv (columns: address,name,size_bytes),
//   sorted by address. Modeled on export_functions.java (Task D6): includes
//   thunks (getFunctions(true)); prints the count and the 5 largest functions.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript export_functions_arm7.java
// @author rune-factory-pc RE project
// @id export_functions_arm7

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.listing.Program;
import ghidra.program.model.listing.Function;

import java.io.File;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

public class export_functions_arm7 extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no active project.");
            return;
        }
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm7").getFile("arm7");
        if (df == null) {
            println("ERROR: /arm7/arm7 not found - run import_arm7.java first (Task E2).");
            return;
        }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);

        List<Function> funcs = new ArrayList<>();
        for (var it = program.getFunctionManager().getFunctions(true); it.hasNext(); ) {
            funcs.add(it.next());
        }
        funcs.sort((a, b) -> a.getEntryPoint().compareTo(b.getEntryPoint()));

        File out = new File("analysis/reports/arm7_functions.csv");
        out.getParentFile().mkdirs();
        try (PrintWriter w = new PrintWriter(out, "UTF-8")) {
            w.println("address,name,size_bytes");
            for (Function f : funcs) {
                String name = f.getName();
                if (name.contains(",") || name.contains("\"")) {
                    name = "\"" + name.replace("\"", "\"\"") + "\"";
                }
                w.println("0x" + Long.toHexString(f.getEntryPoint().getOffset()) + "," +
                    name + "," + f.getBody().getNumAddresses());
            }
        }
        println("Exported " + funcs.size() + " functions to " + out.getPath());

        // 5 largest functions (by body length) for the report summary.
        funcs.sort((a, b) -> Long.compare(b.getBody().getNumAddresses(),
            a.getBody().getNumAddresses()));
        println("5 largest functions:");
        for (int i = 0; i < Math.min(5, funcs.size()); i++) {
            Function f = funcs.get(i);
            println("  0x" + Long.toHexString(f.getEntryPoint().getOffset()) + " " +
                f.getName() + " " + f.getBody().getNumAddresses() + " bytes");
        }
        program.release(this);
    }
}