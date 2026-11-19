#pragma once
#ifdef BUILD_CONTEXT
#define CONTEXT_API __declspec(dllexport)
#else
#define CONTEXT_API __declspec(dllimport)
#endif

class CONTEXT_API Context {
  public:
#ifdef OUTLINED_CONTEXT
    static int &get();
#else
    static int &get() {
        static thread_local int value = 0;
        return value;
    }
#endif
};
extern "C" CONTEXT_API int *library_context();
