// @category RuneFactory
// @Description Import extracted/arm9.bin into the Ghidra project as raw binary
//   ARM9 code at 0x02000000, language ARM:LE:32:v5t (ARMv5TE, little endian).
//   Task D2 (see docs/TASKS.md). Run with:
//     /home/gigabyte/Applications/ghidra_12.2_PUBLIC/support/analyzeHeadless \
//       <projectDir> <projectName> -postScript import_arm9.java [arm9BinPath]
//   The project must already be open (analyzeHeadless -project). Default binary
//   path: extracted/arm9.bin relative to the working directory.
//   Verified against Ghidra 12.2 sources (Base-src.zip / SoftwareModeling-src.zip):
//   - ProgramLoader.builder() + BinaryLoader (ghidra.app.util.importer.ProgramLoader)
//   - BinaryLoader options: "-loader-baseAddr" (OPTION_NAME_BASE_ADDR;
//     Loader.createArg() prepends the "-loader" prefix), "-loader-length",
//     "-loader-fileOffset", "-loader-blockName" (BinaryLoader/Loader sources)
//   - Language id "ARM:LE:32:v5t" exists in Ghidra/Processors/ARM/data/languages/ARM.ldefs
//   - Loaded.save(monitor) persists into the project (ghidra.app.util.opinion.Loaded)
//   Memory blocks ITCM/DTCM/IO are NOT created here (Task D4). Auto-analysis is
//   Task D5; function export is Task D6.
// @author rune-factory-pc RE project
// @id import_arm9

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

public class import_arm9 extends ghidra.app.script.GhidraScript {

    private static final String LANGUAGE_ID = "ARM:LE:32:v5t";
    private static final String PROGRAM_NAME = "arm9";
    private static final String PROJECT_FOLDER = "arm9";
    private static final long LOAD_ADDRESS = 0x02000000L;
    private static final String DEFAULT_BIN = "extracted/arm9.bin";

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
                // Option args are prefixed: Loader.createArg() prepends "-loader"
                // (Loader.COMMAND_LINE_ARG_PREFIX), so the matchable name is
                // "-loader-baseAddr" (BinaryLoader.getDefaultOptions).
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
                    Long.toHexString(LOAD_ADDRESS) + " - check -baseAddr option");
            }
            program.release(this);
        }
        println("Done. Next: Task D4 (ITCM/DTCM/IO blocks), D5 (auto-analysis), " +
            "D6 (function export).");
    }
}