#include "context.h"
#ifdef OUTLINED_CONTEXT
int &Context::get() {
    static thread_local int value = 0;
    return value;
}
#endif
extern "C" CONTEXT_API int *library_context() { return &Context::get(); }
