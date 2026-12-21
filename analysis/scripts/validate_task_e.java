// @category RuneFactory
// @Description Validate Task E (E1-E5) against the live Ghidra project:
//   E1: import_arm7.java exists on disk.
//   E2: program /arm7/arm7 exists, language ARM:LE:32:v4t, block 'ram'
//       0x02380000..0x023a89bf (size 0x289c0 == extracted/arm7.bin length).
//   E3: function count == 489 and instruction count == 16,320 (values
//       recorded in STATE.md after the E3 run).
//   E4: analysis/reports/arm7_functions.csv exists with 490 lines (489
//       functions + header) and every data row's address parses as 0x....
//   E5: programs /overlay_0/overlay_0 (0x8bce0 B @ 0x022d0000) and
//       /overlay_1/overlay_1 (0x20 B @ 0x02400000) exist with language
//       ARM:LE:32:v5t and sizes == extracted/overlays/*.bin lengths.
//   Prints PASS/FAIL per check and a final verdict.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript validate_task_e.java
// @author rune-factory-pc RE project
// @id validate_task_e

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.framework.model.ProjectData;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.MemoryBlock;

import java.io.File;
import java.nio.file.Files;
import java.util.List;

public class validate_task_e extends ghidra.app.script.GhidraScript {

    private int pass = 0;
    private int fail = 0;

    private void check(boolean ok, String desc) {
        if (ok) { pass++; println("PASS: " + desc); }
        else { fail++; println("FAIL: " + desc); }
    }

    @Override
    public void run() throws Exception {
        // E1: import script exists
        check(new File("analysis/scripts/import_arm7.java").isFile(),
            "E1: analysis/scripts/import_arm7.java exists");
        check(new File("analysis/scripts/import_overlays.java").isFile(),
            "E5: analysis/scripts/import_overlays.java exists");

        Project project = getState().getProject();
        check(project != null, "E2: project is open");
        if (project == null) { verdict(); return; }
        ProjectData pd = project.getProjectData();

        // ---- E2/E3: arm7 program ----
        DomainFile df = pd.getRootFolder().getFolder("arm7").getFile("arm7");
        check(df != null, "E2: program /arm7/arm7 exists in project");
        if (df != null) {
            Program program = (Program) df.getDomainObject(this, false, false, monitor);
            AddressSpace space = program.getAddressFactory().getDefaultAddressSpace();

            check(program.getLanguage().getLanguageID().toString().equals("ARM:LE:32:v4t"),
                "E2: language is ARM:LE:32:v4t (actual: " +
                program.getLanguage().getLanguageID() + ")");

            MemoryBlock ram = program.getMemory().getBlock("ram");
            check(ram != null, "E2: block 'ram' exists");
            if (ram != null) {
                check(ram.getStart().equals(space.getAddress(0x02380000L)),
                    "E2: ram starts at 0x02380000 (actual: " + ram.getStart() + ")");
                check(ram.getSize() == 0x289c0L,
                    "E2: ram size 0x289c0 (actual: 0x" +
                    Long.toHexString(ram.getSize()) + ")");
                File bin = new File("extracted/arm7.bin");
                check(bin.isFile() && bin.length() == ram.getSize(),
                    "E2: ram size == extracted/arm7.bin length (" +
                    (bin.isFile() ? bin.length() : -1) + " vs " + ram.getSize() + ")");
            }

            // E3: analysis counts recorded in STATE.md
            long numInstr = program.getListing().getNumInstructions();
            check(numInstr == 16320L,
                "E3: instruction count 16,320 (actual: " + numInstr + ")");
            long numFunc = 0;
            for (var it = program.getFunctionManager().getFunctions(true); it.hasNext(); ) {
                it.next();
                numFunc++;
            }
            check(numFunc == 489L,
                "E3: function count 489 (actual: " + numFunc + ")");
            program.release(this);
        }

        // E4: exported function list
        File csv = new File("analysis/reports/arm7_functions.csv");
        check(csv.isFile(), "E4: analysis/reports/arm7_functions.csv exists");
        if (csv.isFile()) {
            List<String> lines = Files.readAllLines(csv.toPath());
            check(lines.size() == 490,
                "E4: csv has 490 lines (489 functions + header) (actual: " +
                lines.size() + ")");
            check(lines.get(0).equals("address,name,size_bytes"),
                "E4: csv header is address,name,size_bytes (actual: " +
                lines.get(0) + ")");
            boolean addrOk = true;
            for (int i = 1; i < lines.size(); i++) {
                String addr = lines.get(i).split(",")[0];
                if (!addr.matches("0x[0-9a-f]+")) { addrOk = false; break; }
            }
            check(addrOk, "E4: all data rows have well-formed 0x addresses");
        }

        // E5: overlays
        checkOverlay(pd, "overlay_0", 0x022d0000L, 0x8bce0L,
            "extracted/overlays/overlay_0.bin");
        checkOverlay(pd, "overlay_1", 0x02400000L, 0x20L,
            "extracted/overlays/overlay_1.bin");

        verdict();
    }

    private void checkOverlay(ProjectData pd, String name, long expectAddr,
            long expectSize, String binPath) throws Exception {
        DomainFile df = pd.getRootFolder().getFolder(name).getFile(name);
        check(df != null, "E5: program /" + name + "/" + name + " exists in project");
        if (df == null) return;
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        check(program.getLanguage().getLanguageID().toString().equals("ARM:LE:32:v5t"),
            "E5: " + name + " language ARM:LE:32:v5t (actual: " +
            program.getLanguage().getLanguageID() + ")");
        MemoryBlock ram = program.getMemory().getBlocks()[0];
        check(ram.getStart().equals(program.getAddressFactory()
                .getDefaultAddressSpace().getAddress(expectAddr)),
            "E5: " + name + " starts at 0x" + Long.toHexString(expectAddr) +
            " (actual: " + ram.getStart() + ")");
        check(ram.getSize() == expectSize,
            "E5: " + name + " size 0x" + Long.toHexString(expectSize) + " (actual: 0x" +
            Long.toHexString(ram.getSize()) + ")");
        File bin = new File(binPath);
        check(bin.isFile() && bin.length() == expectSize,
            "E5: " + name + " size == " + binPath + " length (" +
            (bin.isFile() ? bin.length() : -1) + " vs " + ram.getSize() + ")");
        program.release(this);
    }

    private void verdict() {
        println("VERDICT: " + pass + " PASS, " + fail + " FAIL" +
            (fail == 0 ? " — Task E validated." : " — Task E NOT validated."));
    }
}