// @category RuneFactory
// @Description Task F1: export strings from /arm9/arm9 to
//   analysis/reports/arm9_strings.txt. Scans every memory block of the
//   program for maximal runs of printable characters:
//     - ASCII:    bytes 0x20..0x7E, run length >= 4
//     - UTF16LE:  (printable ASCII, 0x00) pairs, run length >= 4 chars
//   Output lines: 0x<addr>\t<encoding>\t<string>  (strings contain only
//   printable ASCII, so no escaping needed). Header comment lines start
//   with '#'. Uninitialized blocks (ITCM/DTCM/IO) read as zeros and
//   contribute nothing.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript export_strings_arm9.java
// @author rune-factory-pc RE project
// @id export_strings_arm9

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

import java.io.File;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

public class export_strings_arm9 extends ghidra.app.script.GhidraScript {

    private static final int MIN_LEN = 4;

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no active project.");
            return;
        }
        DomainFile df = project.getProjectData().getRootFolder()
            .getFolder("arm9").getFile("arm9");
        if (df == null) {
            println("ERROR: /arm9/arm9 not found — run import_arm9.java first (Task D3).");
            return;
        }
        Program program = (Program) df.getDomainObject(this, false, false, monitor);
        Memory memory = program.getMemory();

        List<String> lines = new ArrayList<>();
        int asciiCount = 0;
        int utf16Count = 0;

        for (MemoryBlock block : memory.getBlocks()) {
            long size = block.getSize();
            byte[] buf = new byte[(int) size];
            try {
                memory.getBytes(block.getStart(), buf);
            } catch (Exception e) {
                println("WARN: cannot read block " + block.getName() + ": " + e.getMessage());
                continue;
            }
            long base = block.getStart().getOffset();

            // ASCII scan: maximal runs of 0x20..0x7E with length >= MIN_LEN.
            int i = 0;
            while (i < buf.length) {
                if (buf[i] >= 0x20 && buf[i] <= 0x7E) {
                    int j = i;
                    while (j < buf.length && buf[j] >= 0x20 && buf[j] <= 0x7E) {
                        j++;
                    }
                    if (j - i >= MIN_LEN) {
                        String s = new String(buf, i, j - i, "US-ASCII");
                        lines.add("0x" + Long.toHexString(base + i) + "\tASCII\t" + s);
                        asciiCount++;
                    }
                    i = j;
                } else {
                    i++;
                }
            }

            // UTF-16LE scan: runs of (printable ASCII, 0x00) pairs >= MIN_LEN chars.
            i = 0;
            while (i + 1 < buf.length) {
                if (buf[i] >= 0x20 && buf[i] <= 0x7E && buf[i + 1] == 0) {
                    int chars = 0;
                    int j = i;
                    while (j + 1 < buf.length && buf[j] >= 0x20 && buf[j] <= 0x7E &&
                           buf[j + 1] == 0) {
                        chars++;
                        j += 2;
                    }
                    if (chars >= MIN_LEN) {
                        StringBuilder sb = new StringBuilder();
                        for (int k = i; k < j; k += 2) {
                            sb.append((char) buf[k]);
                        }
                        lines.add("0x" + Long.toHexString(base + i) + "\tUTF16LE\t" + sb);
                        utf16Count++;
                    }
                    i = j;
                } else {
                    i++;
                }
            }
        }

        File out = new File("analysis/reports/arm9_strings.txt");
        out.getParentFile().mkdirs();
        try (PrintWriter w = new PrintWriter(out, "UTF-8")) {
            w.println("# ARM9 strings extracted from /arm9/arm9 (project build/rf)");
            w.println("# date: 2026-12-22, script: analysis/scripts/export_strings_arm9.java");
            w.println("# scan: all memory blocks; ASCII runs (0x20..0x7E) len>=" +
                MIN_LEN + "; UTF16LE runs len>=" + MIN_LEN + " chars");
            w.println("# ASCII: " + asciiCount + ", UTF16LE: " + utf16Count +
                ", total: " + lines.size());
            for (String line : lines) {
                w.println(line);
            }
        }
        println("Scanned blocks: " + memory.getBlocks().length);
        println("ASCII strings (len>=" + MIN_LEN + "): " + asciiCount);
        println("UTF16LE strings (>=" + MIN_LEN + " chars): " + utf16Count);
        println("Exported " + lines.size() + " strings to " + out.getPath());
        program.release(this);
    }
}