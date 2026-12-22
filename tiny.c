__declspec(dllimport) void __stdcall ExitProcess(unsigned int code);

void entry(void)
{
    ExitProcess(42);
}
