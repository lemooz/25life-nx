// 25 to Life NX: Button icon hook placeholder (no-op until title-specific prompt textures are mapped).
#include <cstdint>
#include <filesystem>

namespace game::buttons {

void Init(const std::filesystem::path&) {}
void MaybeSwapIcon(uint8_t*, uint32_t, uint32_t) {}

}  // namespace game::buttons
