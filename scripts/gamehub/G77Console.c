#include <windows.h>
#include <wchar.h>

/* GameHub/Wine: give the game's console calls an actual console. */
int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR args, int show)
{
    (void)inst; (void)prev; (void)args; (void)show;
    WCHAR path[MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, path, MAX_PATH);
    if (!n || n >= MAX_PATH)
        return ERROR_BAD_PATHNAME;
    WCHAR *slash = wcsrchr(path, L'\\');
    if (!slash)
        return ERROR_BAD_PATHNAME;
    *slash = 0;
    if (!SetCurrentDirectoryW(path))
        return (int)GetLastError();

    STARTUPINFOW si = { .cb = sizeof(si) };
    PROCESS_INFORMATION pi;
    WCHAR command[] = L"Absolum.exe";
    if (!CreateProcessW(L".\\Absolum.exe", command, NULL, NULL, FALSE,
                        CREATE_NEW_CONSOLE, NULL, path, &si, &pi))
        return (int)GetLastError();

    CloseHandle(pi.hThread);
    DWORD code;
    if (WaitForSingleObject(pi.hProcess, INFINITE) != WAIT_OBJECT_0 ||
        !GetExitCodeProcess(pi.hProcess, &code))
        code = GetLastError();
    CloseHandle(pi.hProcess);
    return (int)code;
}
