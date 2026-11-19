#include "context.h"
#include <cstdio>
#include <thread>

int main() {
    auto *main_context = &Context::get();
    *main_context = 17;
    bool same = main_context == library_context();
    bool thread_ok = false;
    std::thread worker([&] {
        auto *local = &Context::get();
        thread_ok =
            local == library_context() && local != main_context && *local == 0;
        *local = 29;
        thread_ok = thread_ok && *library_context() == 29;
    });
    worker.join();
    std::printf("same context across DLL: %d; thread isolation: %d\n", same,
                thread_ok);
    return same && thread_ok && *main_context == 17 ? 0 : 1;
}
