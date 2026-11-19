#include <stdexcept>

void library_throw() { throw std::runtime_error("from library"); }

void library_rethrow(void (*callback)()) {
    try {
        callback();
    } catch (...) {
        throw;
    }
}
