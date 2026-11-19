#include <stdexcept>
#include <string>
#include <thread>

void library_throw();
void library_rethrow(void (*callback)());

int main() {
    int caught = 0;
    std::thread worker([&] {
        for (int i = 0; i < 50; ++i) {
            try {
                library_rethrow(
                    [] { throw std::runtime_error("from executable"); });
            } catch (const std::runtime_error &error) {
                caught += std::string(error.what()) == "from executable";
            }
            try {
                library_throw();
            } catch (const std::runtime_error &error) {
                caught += std::string(error.what()) == "from library";
            }
        }
    });
    worker.join();
    return caught == 100 ? 0 : 1;
}
