// @category RuneFactory
// @Description Task D5: run auto-analysis on the arm9 program in the current
//   project. Uses the same path as analyzeHeadless's own analysis
//   (HeadlessAnalyzer.analyzeProgram): AutoAnalysisManager -> initializeOptions
//   -> reAnalyzeAll(null) -> startAnalysis, inside a transaction.
//   Error capture: a log4j Core appender collects ERROR-level events logged
//   during analysis (analyzer failures go through Msg.showError -> log4j,
//   not MessageLog). After analysis, reports instruction/function counts and
//   the captured errors.
//   Run: analyzeHeadless build rf -scriptPath analysis/scripts -postScript run_analysis.java
// @author rune-factory-pc RE project
// @id run_analysis

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFile;
import ghidra.app.plugin.core.analysis.AutoAnalysisManager;
import ghidra.program.model.listing.Program;
import ghidra.util.task.TaskMonitor;

import org.apache.logging.log4j.Level;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.core.LogEvent;

import java.util.List;
import java.util.ArrayList;
import java.util.concurrent.ConcurrentLinkedQueue;

public class run_analysis extends ghidra.app.script.GhidraScript {

    // Captures ERROR-level log4j events during analysis.
    private static class ErrorCollector implements org.apache.logging.log4j.core.Appender {
        private final ConcurrentLinkedQueue<String> errors = new ConcurrentLinkedQueue<>();
        private final String name = "ErrorCollector";

        @Override
        public void append(LogEvent event) {
            if (event.getLevel().isMoreSpecificThan(Level.INFO)) {
                String msg = event.getMessage().getFormattedMessage();
                String logger = event.getLoggerName();
                errors.add(logger + ": " + msg);
                Throwable t = event.getThrown();
                if (t != null) {
                    errors.add("  caused by: " + t);
                }
            }
        }
        @Override
        public String getName() { return name; }
        @Override
        public org.apache.logging.log4j.core.Layout<? extends java.io.Serializable> getLayout() {
            return null;
        }
        @Override
        public boolean ignoreExceptions() { return true; }
        @Override
        public org.apache.logging.log4j.core.ErrorHandler getHandler() { return null; }
        @Override
        public void setHandler(org.apache.logging.log4j.core.ErrorHandler handler) { }
        @Override
        public void start() { }
        @Override
        public void stop() { }
        @Override
        public boolean isStarted() { return true; }
        @Override
        public boolean isStopped() { return false; }
        @Override
        public org.apache.logging.log4j.core.LifeCycle.State getState() {
            return org.apache.logging.log4j.core.LifeCycle.State.STARTED;
        }
        @Override
        public void initialize() { }
    }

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

        // Attach error collector to the log4j root logger (ERROR and above).
        ErrorCollector collector = new ErrorCollector();
        org.apache.logging.log4j.core.Logger root =
            (org.apache.logging.log4j.core.Logger) LogManager.getRootLogger();
        root.addAppender(collector);

        AutoAnalysisManager mgr = AutoAnalysisManager.getAnalysisManager(program);
        mgr.initializeOptions();

        int txId = program.startTransaction("auto-analysis (Task D5)");
        try {
            println("Running auto-analysis on " + df.getPathname() +
                " (language " + program.getLanguage().getLanguageID() + ")...");
            long t0 = System.currentTimeMillis();
            mgr.reAnalyzeAll(null);
            mgr.startAnalysis(TaskMonitor.DUMMY);
            long secs = (System.currentTimeMillis() - t0) / 1000;
            println("Auto-analysis finished in " + secs + " s.");
        } finally {
            program.endTransaction(txId, true);
            root.removeAppender(collector);
        }
        // Persist to the project database (endTransaction alone does NOT save).
        program.save("Task D5: auto-analysis", monitor);

        // Report results.
        long numInstr = program.getListing().getNumInstructions();
        long numFunc = 0;
        for (var it = program.getFunctionManager().getFunctions(true); it.hasNext(); ) {
            it.next();
            numFunc++;
        }
        println("Instructions disassembled: " + numInstr);
        println("Functions created: " + numFunc);
        List<String> errors = new ArrayList<>(collector.errors);
        println("ERROR-level log events during analysis: " + errors.size());
        int shown = 0;
        for (String e : errors) {
            if (shown++ >= 20) {
                println("  ... (" + (errors.size() - shown + 1) + " more)");
                break;
            }
            println("  ERROR: " + e);
        }
        if (errors.isEmpty()) {
            println("VERDICT: auto-analysis completed without errors.");
        } else {
            println("VERDICT: analysis completed WITH " + errors.size() +
                " error(s) — review above.");
        }
        program.release(this);
    }
}