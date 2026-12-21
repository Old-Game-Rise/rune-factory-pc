// @category RuneFactory
// @Description Import the extracted overlay binaries into the Ghidra project as
//   raw binary ARM code at their OVT load addresses. Task E5 (see docs/TASKS.md).
//   Modeled on import_arm7.java / import_arm9.java; loader-arg details verified
//   there against Ghidra 12.2 (use -loader-baseAddr, not -baseAddr).
//   Run with (from project root):
//     /home/gigabyte/Applications/ghidra_12.2_PUBLIC/support/analyzeHeadless \
//       build rf -scriptPath analysis/scripts -postScript import_overlays.java
//   The project must already exist (analyzeHeadless build rf).
//   Overlay facts (STATE.md "Overlay binaries extracted", OVT @ ROM 0x126e00,
//   verified 2026-12-20/21):
//     overlay_0.bin: 572,640 B (0x8bce0) -> load 0x022d0000, ARM:LE:32:v5t
//                    (first word 0xe59f0008, valid ARM; sha256 84f5e974...)
//     overlay_1.bin: 32 B all-zero     -> load 0x02400000, ARM:LE:32:v5t
//                    (sha256 66687aad...)
//   ARM7 overlay table: absent (header 0x58/0x5C = 0/0), so no ARM7 overlays.
// @author rune-factory-pc RE project
// @id import_overlays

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

public class import_overlays extends ghidra.app.script.GhidraScript {

    private static final String LANGUAGE_ID = "ARM:LE:32:v5t";

    private static class Overlay {
        final String name;
        final String binPath;
        final long loadAddress;
        final long expectedSize;

        Overlay(String name, String binPath, long loadAddress, long expectedSize) {
            this.name = name;
            this.binPath = binPath;
            this.loadAddress = loadAddress;
            this.expectedSize = expectedSize;
        }
    }

    private static final Overlay[] OVERLAYS = {
        new Overlay("overlay_0", "extracted/overlays/overlay_0.bin",
            0x022d0000L, 0x8bce0L),
        new Overlay("overlay_1", "extracted/overlays/overlay_1.bin",
            0x02400000L, 0x20L),
    };

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no active project. Run via analyzeHeadless build rf.");
            return;
        }
        Language language =
            ghidra.program.util.DefaultLanguageService.getLanguageService()
                .getLanguage(new LanguageID(LANGUAGE_ID));
        TaskMonitor mon = monitor;

        for (Overlay ov : OVERLAYS) {
            File bin = new File(ov.binPath);
            if (!bin.isFile()) {
                println("ERROR: binary not found: " + bin.getAbsolutePath() +
                    " — aborting (no partial imports).");
                return;
            }
            if (bin.length() != ov.expectedSize) {
                println("ERROR: " + ov.binPath + " size " + bin.length() +
                    " != expected " + ov.expectedSize + " — aborting.");
                return;
            }
            if (project.getProjectData().getRootFolder().getFile(ov.name) != null) {
                println("ERROR: program '" + ov.name + "' already exists in project. " +
                    "Delete it or rename before re-importing.");
                return;
            }

            println("Importing " + ov.name + ": " + bin.getAbsolutePath() +
                " (" + bin.length() + " bytes) at 0x" +
                Long.toHexString(ov.loadAddress) + " as " + LANGUAGE_ID);

            try (LoadResults<Program> results = ProgramLoader.builder()
                    .source(bin)
                    .project(project)
                    .projectFolderPath(ov.name)
                    .name(ov.name)
                    .loaders(BinaryLoader.class)
                    .language(language)
                    .compiler("default")
                    .addLoaderArg("-loader-baseAddr",
                        "0x" + Long.toHexString(ov.loadAddress))
                    .monitor(mon)
                    .load()) {

                Loaded<Program> loaded = results.getPrimary();
                Program program = loaded.getDomainObject(this);
                DomainFile df = loaded.save(mon);
                println("  Saved program to project: " + df.getPathname());

                Address start = program.getMemory().getBlocks()[0].getStart();
                long size = program.getMemory().getSize();
                println("  Blocks: " + program.getMemory().getBlocks().length +
                    ", first block at " + start + ", memory size 0x" +
                    Long.toHexString(size));
                if (!start.equals(program.getAddressFactory()
                        .getDefaultAddressSpace().getAddress(ov.loadAddress))) {
                    println("  WARNING: first block does not start at 0x" +
                        Long.toHexString(ov.loadAddress));
                }
                if (bin.length() != size) {
                    println("  WARNING: imported size " + size + " != file size " +
                        bin.length());
                }
                program.release(this);
            }
        }
        println("Done. Both overlays imported. Next: auto-analysis of the " +
            "overlay programs if/when desired (separate task).");
    }
}