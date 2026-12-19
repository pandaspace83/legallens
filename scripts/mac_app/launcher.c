// LegalLens.app's program (DT-4.4). It runs the project's own Python inside this process, so macOS sees one app named
// LegalLens, with its icon, instead of "python3". The three paths are set by scripts/build_mac_app.sh.

#include <CoreFoundation/CoreFoundation.h>
#include <dlfcn.h>
#include <stdlib.h>
#include <unistd.h>

static int moved(void) {
    CFUserNotificationDisplayAlert(
        0, kCFUserNotificationStopAlertLevel, NULL, NULL, NULL, CFSTR("LegalLens can’t find its files"),
        CFSTR("The LegalLens project folder was moved, or its Python was updated. Run scripts/build_mac_app.sh in it again."),
        CFSTR("Quit"), NULL, NULL, NULL);
    return 1;
}

int main(void) {
    char *argv[] = {PYTHON, "-I", "-m", "legallens.cli", "desktop", "--log-to-file", NULL};
    // An app opened from Finder gets a short PATH, without Homebrew's programs (Tesseract reads scanned pages).
    setenv("PATH", "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", 1);
    // Settings may come from backend/.env, which is looked for in the current folder.
    if (chdir(BACKEND) != 0 || access(PYTHON, X_OK) != 0) return moved();
    void *python = dlopen(LIBPYTHON, RTLD_NOW | RTLD_GLOBAL);
    int (*run)(int, char **) = python ? (int (*)(int, char **))dlsym(python, "Py_BytesMain") : NULL;
    return run ? run(6, argv) : moved();
}
