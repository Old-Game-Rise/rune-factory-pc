// @category RuneFactory
// @Description Remove the program 'arm9' from the current project (Task D3 fix:
//   the first import loaded at 0x00000000 because -baseAddr was passed without
//   the "-loader" prefix; the bad program is deleted so it can be re-imported).
// @author rune-factory-pc RE project
// @id remove_arm9

import ghidra.framework.model.Project;
import ghidra.framework.model.DomainFolder;

public class remove_arm9 extends ghidra.app.script.GhidraScript {

    @Override
    public void run() throws Exception {
        Project project = getState().getProject();
        if (project == null) {
            println("ERROR: no active project.");
            return;
        }
        DomainFolder root = project.getProjectData().getRootFolder();
        DomainFolder arm9Folder = root.getFolder("arm9");
        if (arm9Folder != null) {
            for (DomainFolder sub : arm9Folder.getFolders()) {
                for (var f : sub.getFiles()) {
                    f.delete();
                }
                sub.delete();
            }
            for (var f : arm9Folder.getFiles()) {
                f.delete();
            }
            arm9Folder.delete();
            println("Deleted folder /arm9");
        }
        if (root.getFile("arm9") != null) {
            root.getFile("arm9").delete();
            println("Deleted file /arm9");
        }
        println("Done.");
    }
}