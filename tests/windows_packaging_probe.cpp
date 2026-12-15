#define SDL_MAIN_HANDLED
#include <SDL2/SDL.h>
#include <pixman-1/pixman.h>
#include <cstdio>
int main() {
    SDL_version version;
    SDL_GetVersion(&version);
    const int pixman = pixman_version();
    std::printf("SDL %d.%d.%d, Pixman %d\n",
                version.major, version.minor, version.patch, pixman);
    return (version.major == 2 && pixman > 0) ? 0 : 1;
}
