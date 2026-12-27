// 25 to Life NX: Runtime visual button prompt icon swapper (A <-> B, X <-> Y).
// Reads the four 32x32 BC2/DXT3 Xbox face button textures directly from the user's own
// extracted game/DATA_XBOX/main.hog (SCREENS\BUTTON1.DXD=A, BUTTON2.DXD=B, BUTTON4.DXD=X,
// BUTTON3.DXD=Y) at startup — zero copyrighted art in source — and swaps matching 32x32
// textures live on GPU upload when swap_ab / swap_xy are enabled in the Port Menu.
#include <array>
#include <atomic>
#include <cctype>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

#include "common/options.h"
#include "core/log.h"

namespace game::buttons {

namespace {

constexpr size_t kBc2Icon32Bytes = 1024;  // 32x32 BC2/DXT3 = 8x8 blocks * 16 bytes

// 0=A (BUTTON1), 1=B (BUTTON2), 2=X (BUTTON4), 3=Y (BUTTON3)
std::array<uint8_t, kBc2Icon32Bytes> g_bc2[4]{};
uint64_t g_bc2_hash[4]{};
std::atomic<bool> g_ready{false};

uint32_t ReadLE32(const uint8_t* p) {
    return uint32_t(p[0]) | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24);
}

uint64_t Fnv64(const uint8_t* data, size_t len) {
    uint64_t h = 14695981039346656037ull;
    for (size_t i = 0; i < len; i++) {
        h ^= data[i];
        h *= 1099511628211ull;
    }
    return h;
}

bool EqualsIgnoreCase(const char* a, const char* b) {
    while (*a && *b) {
        if (std::toupper(static_cast<unsigned char>(*a)) != std::toupper(static_cast<unsigned char>(*b)))
            return false;
        ++a;
        ++b;
    }
    return *a == '\0' && *b == '\0';
}

}  // namespace

void Init(const std::filesystem::path& game_dir) {
    if (g_ready.load(std::memory_order_relaxed)) return;

    std::filesystem::path hog_path = game_dir / "DATA_XBOX" / "main.hog";
    FILE* f = std::fopen(hog_path.string().c_str(), "rb");
    if (!f) {
        hog_path = game_dir / "data_xbox" / "main.hog";
        f = std::fopen(hog_path.string().c_str(), "rb");
    }
    if (!f) {
        LOGI("buttons: main.hog not found under %s, visual button swap disabled", game_dir.string().c_str());
        return;
    }

    uint8_t hdr[32]{};
    if (std::fread(hdr, 1, sizeof(hdr), f) != sizeof(hdr)) {
        std::fclose(f);
        return;
    }
    const uint32_t sector = ReadLE32(hdr + 4);
    const uint32_t count = ReadLE32(hdr + 16);
    const uint32_t tbl_sz = ReadLE32(hdr + 20);
    if (sector < 32 || count == 0 || count > 65536 || tbl_sz < count * 16 || tbl_sz > 8u * 1024u * 1024u) {
        std::fclose(f);
        return;
    }

    std::vector<uint8_t> tbl(tbl_sz);
    if (std::fseek(f, long(sector), SEEK_SET) != 0 || std::fread(tbl.data(), 1, tbl_sz, f) != tbl_sz) {
        std::fclose(f);
        return;
    }

    // 25 to Life Xbox mapping: BUTTON1=A (Green), BUTTON2=B (Red), BUTTON4=X (Blue), BUTTON3=Y (Yellow)
    constexpr const char* kTargets[4] = {
        "SCREENS\\BUTTON1.DXD",
        "SCREENS\\BUTTON2.DXD",
        "SCREENS\\BUTTON4.DXD",
        "SCREENS\\BUTTON3.DXD",
    };

    bool got[4] = {false, false, false, false};
    for (uint32_t i = 0; i < count; i++) {
        const uint32_t noff = ReadLE32(tbl.data() + i * 16);
        const uint32_t foff = ReadLE32(tbl.data() + i * 16 + 4);
        const uint32_t fsz = ReadLE32(tbl.data() + i * 16 + 8);
        if (noff < sector || noff - sector >= tbl_sz || fsz < kBc2Icon32Bytes) continue;
        const size_t tidx = noff - sector;
        const char* name = reinterpret_cast<const char*>(tbl.data() + tidx);
        const size_t maxlen = tbl_sz - tidx;
        if (std::memchr(name, '\0', maxlen) == nullptr) continue;

        for (int b = 0; b < 4; b++) {
            if (!got[b] && EqualsIgnoreCase(name, kTargets[b])) {
                if (std::fseek(f, long(foff), SEEK_SET) == 0 &&
                    std::fread(g_bc2[b].data(), 1, kBc2Icon32Bytes, f) == kBc2Icon32Bytes) {
                    g_bc2_hash[b] = Fnv64(g_bc2[b].data(), kBc2Icon32Bytes);
                    got[b] = true;
                }
            }
        }
    }
    std::fclose(f);

    if (got[0] && got[1] && got[2] && got[3]) {
        g_ready.store(true, std::memory_order_release);
        LOGI("buttons: loaded 4 face button icons (32x32 BC2) from main.hog for live A/B & X/Y visual swap");
    } else {
        LOGW("buttons: only found %d/4 face button icons in main.hog",
             int(got[0]) + int(got[1]) + int(got[2]) + int(got[3]));
    }
}

void MaybeSwapIcon(uint8_t* data, uint32_t w, uint32_t h, size_t bytes) {
    if (!data || w != 32 || h != 32 || bytes != kBc2Icon32Bytes) return;
    if (!g_ready.load(std::memory_order_acquire)) return;

    const auto& opt = game::Opt();
    if (!opt.swap_ab && !opt.swap_xy) return;

    const uint64_t hval = Fnv64(data, kBc2Icon32Bytes);
    if (opt.swap_ab) {
        if (hval == g_bc2_hash[0]) {
            std::memcpy(data, g_bc2[1].data(), kBc2Icon32Bytes);
            return;
        }
        if (hval == g_bc2_hash[1]) {
            std::memcpy(data, g_bc2[0].data(), kBc2Icon32Bytes);
            return;
        }
    }
    if (opt.swap_xy) {
        if (hval == g_bc2_hash[2]) {
            std::memcpy(data, g_bc2[3].data(), kBc2Icon32Bytes);
            return;
        }
        if (hval == g_bc2_hash[3]) {
            std::memcpy(data, g_bc2[2].data(), kBc2Icon32Bytes);
            return;
        }
    }
}

}  // namespace game::buttons
