// @category RuneFactory
// @Description Import extracted/arm7.bin into the Ghidra project as raw binary
//   ARM7 code at 0x02380000, language ARM:LE:32:v4t (ARMv4T, little endian).
//   Task E1 (see docs/TASKS.md). Modeled on import_arm9.java (Task D2/D3);
//   all loader-arg details verified there against Ghidra 12.2 sources.
//   Run with:
//     /home/gigabyte/Applications/ghidra_12.2_PUBLIC/support/analyzeHeadless \
//       build rf -scriptPath analysis/scripts -postScript import_arm7.java \
//       extracted/arm7.bin
//   The project must already exist (analyzeHeadless build rf). Default binary
//   path: extracted/arm7.bin relative to the working directory.
//   ARM7 facts (STATE.md "ROM Facts", verified 2026-12-20): ROM offset
//   0x1b3000, load 0x02380000, entry 0x02380000, size 166,336 (0x289c0),
//   sha256 50437f37...161 (faithful copy of ROM region).
//   Language id "ARM:LE:32:v4t" verified present in
//   Ghidra/Processors/ARM/data/languages/ARM.ldefs (2026-12-22).
// @author rune-factory-pc RE project
// @id import_arm7

import ghidra.app.util.importer.ProgramLoader;
import ghidra.app.util.opinion.BinaryLoader;
import ghidra.app.util.opinion.LoadResults;
import ghidra.app.util.opinion.Loaded;
import ghidra.framework.model.DomainFile;
import ghidra.framework.model.Project;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Language;
import ghidra.program.model.lang.LanguageID;
import ghidra.program.model.listing.Program;
import ghidra.util.task.TaskMonitor;

import java.io.File;

public class import_arm7 extends ghidra.app.script.GhidraScript {

    private static final String LANGUAGE_ID = "ARM:LE:32:v4t";
    private static final String PROGRAM_NAME = "arm7";
    private static final String PROJECT_FOLDER = "arm7";
    private static final long LOAD_ADDRESS = 0x02380000L;
    private static final String DEFAULT_BIN = "extracted/arm7.bin";

    @Override
    public void run() throws Exception {
        String[] scriptArgs = getScriptArgs();
        String binPath = (scriptArgs != null && scriptArgs.length > 0) ? scriptArgs[0] : DEFAULT_BIN;
        File bin = new File(binPath);
        if (!bin.isFile()) {
            println("ERROR: binary not found: " + bin.getAbsolutePath());
            return;
        }
        println("Importing " + bin.getAbsolutePath() + " (" + bin.length() + " bytes)");
        println("Language: " + LANGUAGE_ID + "  Load address: 0x" +
            Long.toHexString(LOAD_ADDRESS));

        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no active project. Run via analyzeHeadless -project.");
            return;
        }

        // Refuse to clobber an existing program with the same name.
        if (project.getProjectData().getRootFolder().getFile(PROGRAM_NAME) != null) {
            println("ERROR: program '" + PROGRAM_NAME + "' already exists in project. " +
                "Delete it or rename before re-importing.");
            return;
        }

        Language language =
            ghidra.program.util.DefaultLanguageService.getLanguageService()
                .getLanguage(new LanguageID(LANGUAGE_ID));

        TaskMonitor mon = monitor;
        try (LoadResults<Program> results = ProgramLoader.builder()
                .source(bin)
                .project(project)
                .projectFolderPath(PROJECT_FOLDER)
                .name(PROGRAM_NAME)
                .loaders(BinaryLoader.class)
                .language(language)
                .compiler("default")
                // Loader option args are prefixed: Loader.createArg() prepends
                // "-loader" (COMMAND_LINE_ARG_PREFIX), so the matchable name is
                // "-loader-baseAddr" (see import_arm9.java / Task D3 correction).
                .addLoaderArg("-loader-baseAddr", "0x" + Long.toHexString(LOAD_ADDRESS))
                .monitor(mon)
                .load()) {

            Loaded<Program> loaded = results.getPrimary();
            Program program = loaded.getDomainObject(this);
            DomainFile df = loaded.save(mon);
            println("Saved program to project: " + df.getPathname());

            Address start = program.getMemory().getBlocks()[0].getStart();
            long size = program.getMemory().getSize();
            println("Program blocks: " + program.getMemory().getBlocks().length +
                ", first block starts at " + start + ", memory size 0x" +
                Long.toHexString(size));
            if (!start.equals(program.getAddressFactory()
                    .getDefaultAddressSpace().getAddress(LOAD_ADDRESS))) {
                println("WARNING: first block does not start at 0x" +
                    Long.toHexString(LOAD_ADDRESS) + " - check -loader-baseAddr option");
            }
            if (bin.length() != size) {
                println("WARNING: imported size " + size + " != file size " + bin.length());
            }
            program.release(this);
        }
        println("Done. Next: Task E2 (import into project), E3 (auto-analysis), " +
            "E4 (function export).");
    }
}